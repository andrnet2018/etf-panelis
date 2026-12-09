from contextlib import redirect_stderr, redirect_stdout
from email.message import Message
from io import BytesIO, StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from import_sec_catalog import SEED_CATALOG, SEC_URL, download, main


class CatalogImportTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(self.enterContext(TemporaryDirectory(dir=SEED_CATALOG.parent)))
        self.input = self.directory / "sec.json"
        self.fixture = {
            "fields": ["cik", "name", "ticker", "exchange"],
            "data": [
                [1, "Unverified MSFT", "msft", "NASDAQ"],
                [2, "Same symbol, another venue", "MSFT", "NYSE"],
                [3, "A new listing", "TWIN", "Nasdaq"],
                [3, "A repeated listing", "twin", "Nasdaq"],
                [4, "Outside this import", "OTCX", "OTC"],
                [5, "No venue", "NONE", None],
            ],
        }
        self.input.write_text(json.dumps(self.fixture), encoding="utf-8")
        self.args = ["--input", str(self.input), "--output-dir", str(self.directory)]

    def import_locally(self):
        with patch("import_sec_catalog.download") as remote, redirect_stdout(StringIO()):
            self.assertEqual(main(self.args), 0)
        remote.assert_not_called()
        (output,) = self.directory.glob("catalog-*-sec.json")
        return output

    def test_import_twice_preserves_seed_and_deduplicates_by_symbol_and_exchange(self):
        output = self.import_locally()
        first = output.read_bytes()
        self.assertEqual(self.import_locally().read_bytes(), first)
        result = json.loads(first)
        seed = json.loads(SEED_CATALOG.read_text(encoding="utf-8"))["listings"]
        self.assertEqual(result["listings"][:len(seed)], seed)
        self.assertEqual(result["listings"][len(seed):], [
            {"symbol": "MSFT", "name": "Same symbol, another venue", "exchange": "NYSE", "kind": None, "currency": None},
            {"symbol": "TWIN", "name": "A new listing", "exchange": "Nasdaq", "kind": None, "currency": None},
        ])
        self.assertEqual(result["sec_import"]["added"], 2)
        self.assertEqual(result["sec_import"]["counts_by_exchange"], {
            "Euronext Milan": 1, "NYSE": 3, "NYSE Arca": 5, "Nasdaq": 12, "Xetra": 2,
        })

    def test_invalid_input_leaves_the_existing_snapshot_byte_for_byte(self):
        output = self.import_locally()
        original = output.read_bytes()
        for invalid in ("{", '{"fields": ["ticker"], "data": [["MSFT"]]}', json.dumps({
            **self.fixture, "data": [[1, "A valid row", "GOOD", "Nasdaq"], ["malformed"]],
        })):
            with self.subTest(invalid=invalid), redirect_stderr(StringIO()):
                self.input.write_text(invalid, encoding="utf-8")
                self.assertEqual(main(self.args), 1)
                self.assertEqual(output.read_bytes(), original)

    def test_http_refusal_keeps_the_snapshot_and_does_not_retry(self):
        output = self.import_locally()
        original = output.read_bytes()
        error = HTTPError(SEC_URL, 403, "Forbidden", Message(), None)
        with patch("import_sec_catalog.download", side_effect=error) as remote, redirect_stderr(StringIO()) as stderr:
            self.assertEqual(main(["--output-dir", str(self.directory)]), 1)
            self.assertIn("HTTP 403", stderr.getvalue())
        remote.assert_called_once()
        self.assertEqual(output.read_bytes(), original)

    def test_failed_replace_leaves_the_existing_snapshot_and_cleans_up(self):
        output = self.import_locally()
        original = output.read_bytes()
        changed = {**self.fixture, "data": [*self.fixture["data"], [42, "Extra listing", "EXTRA", "NYSE"]]}
        self.input.write_text(json.dumps(changed), encoding="utf-8")
        with patch.object(Path, "replace", side_effect=PermissionError), redirect_stderr(StringIO()):
            self.assertEqual(main(self.args), 1)
        self.assertEqual(output.read_bytes(), original)
        self.assertEqual(set(self.directory.iterdir()), {self.input, output})

    def test_download_uses_a_declared_user_agent_and_one_open(self):
        with patch("import_sec_catalog.build_opener") as make_opener:
            opener = make_opener.return_value
            opener.open.return_value = BytesIO(json.dumps(self.fixture).encode())
            self.assertEqual(download("ETF-Panelis test"), self.fixture)
        opener.open.assert_called_once()
        (request,) = opener.open.call_args.args
        self.assertEqual(request.full_url, SEC_URL)
        self.assertEqual(request.get_header("User-agent"), "ETF-Panelis test")
