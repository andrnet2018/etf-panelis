"""Import the SEC ticker/exchange file into a dated local catalogue."""

import argparse
from collections import Counter
from datetime import date
import json
from os import getenv
from pathlib import Path
import re
import sys
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

SEC_URL = "https://www.sec.gov/files/company_tickers_exchange.json"
DEFAULT_USER_AGENT = "ETF-Panelis/1.0 (local catalogue import)"
PROJECT_DIR = Path(__file__).resolve().parent
SEED_CATALOG = PROJECT_DIR / "catalog-2026-12-09.json"
EXCHANGES = {"nasdaq": "Nasdaq", "nyse": "NYSE"}


class RejectRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def download(user_agent):
    request = Request(SEC_URL, headers={"User-Agent": user_agent, "Accept": "application/json"})
    with build_opener(RejectRedirects()).open(request, timeout=20) as response:
        return json.load(response)


def sec_listings(document):
    if not isinstance(document, dict):
        raise ValueError("SEC faila saknei jābūt JSON objektam.")
    fields, rows = document.get("fields"), document.get("data")
    if (not isinstance(fields, list) or not all(isinstance(field, str) for field in fields)
            or len(fields) != len(set(fields)) or not isinstance(rows, list) or not rows):
        raise ValueError("SEC failā vajadzīgi derīgi lauki 'fields' un 'data'.")
    if not {"cik", "name", "ticker", "exchange"}.issubset(fields):
        raise ValueError("SEC failā trūkst paredzēto kolonnu.")

    for number, row in enumerate(rows, start=1):
        if not isinstance(row, list) or len(row) != len(fields):
            raise ValueError(f"Nederīgs SEC ieraksts #{number}.")
        record = dict(zip(fields, row))
        exchange = record["exchange"]
        if exchange is None:
            continue
        if not isinstance(exchange, str):
            raise ValueError(f"Nederīga birža SEC ierakstā #{number}.")
        market = EXCHANGES.get(exchange.strip().casefold())
        if market is None:
            continue
        name, symbol, cik = record["name"], record["ticker"], record["cik"]
        if (type(cik) is not int or cik <= 0 or not isinstance(name, str) or not name.strip()
                or not isinstance(symbol, str) or not re.fullmatch(r"[A-Z0-9][A-Z0-9.\-+^$=/]*", symbol.strip().upper())):
            raise ValueError(f"Nederīgs Nasdaq vai NYSE ieraksts #{number}.")
        yield {"symbol": symbol.strip().upper(), "name": name.strip(), "exchange": market,
               "kind": None, "currency": None}


def merge(seed, sec_document):
    listings = list(seed["listings"])
    seen = {(row["symbol"].casefold(), row["exchange"].casefold()) for row in listings}
    imported = list(sec_listings(sec_document))
    if not imported:
        raise ValueError("SEC failā nav Nasdaq vai NYSE kotējumu.")
    for row in imported:
        key = (row["symbol"].casefold(), row["exchange"].casefold())
        if key not in seen:
            listings.append(row)
            seen.add(key)
    return listings


def write_catalog(path, data):
    temp_path = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=path.parent, delete=False) as temp:
            temp_path = Path(temp.name)
            json.dump(data, temp, ensure_ascii=False, indent=2)
            temp.write("\n")
        temp_path.replace(path)
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, help="Read an existing SEC JSON file without accessing the network.")
    parser.add_argument("--output-dir", type=Path, default=PROJECT_DIR, help="Directory for the dated snapshot.")
    args = parser.parse_args(argv)

    try:
        seed = json.loads(SEED_CATALOG.read_text(encoding="utf-8"))
        user_agent = getenv("SEC_USER_AGENT", DEFAULT_USER_AGENT).strip() or DEFAULT_USER_AGENT
        document = json.loads(args.input.read_text(encoding="utf-8-sig")) if args.input else download(user_agent)
        listings = merge(seed, document)
        imported_on = date.today().isoformat()
        counts = dict(sorted(Counter(row["exchange"] for row in listings).items()))
        added = len(listings) - len(seed["listings"])
        output = args.output_dir / f"catalog-{imported_on}-sec.json"
        write_catalog(output, {
            **seed,
            "sec_import": {"source": SEC_URL, "imported_on": imported_on,
                           "input": "local_file" if args.input else "download",
                           "added": added, "counts_by_exchange": counts},
            "listings": listings,
        })
    except HTTPError as exc:
        print(f"SEC imports neizdevās (HTTP {exc.code}). Katalogs saglabāts.", file=sys.stderr)
        return 1
    except (OSError, URLError, ValueError, KeyError, TypeError) as exc:
        print(f"SEC imports neizdevās: {exc}. Katalogs saglabāts.", file=sys.stderr)
        return 1

    print(f"{output.name}: {added} pievienoti, {len(listings)} kopā.")
    print(", ".join(f"{exchange}: {count}" for exchange, count in counts.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
