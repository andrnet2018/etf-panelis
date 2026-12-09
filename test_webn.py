from io import StringIO
from os import environ
from pathlib import Path
import unittest
from unittest.mock import patch
import pandas as pd
from streamlit.testing.v1 import AppTest
from webn import read_csv, technical
from instruments import WEBN, MSFT, search
from types import SimpleNamespace

def series(values):
    return pd.Series(values, index=pd.bdate_range("2025-01-02", periods=len(values)), dtype=float)

class AnalysisTests(unittest.TestCase):
    def test_up(self):
        frame, rsi, change, score, rules = technical(series(range(1,201)))
        self.assertEqual(frame["SMA 200"].iloc[-1], 100.5)
        self.assertEqual(frame["SMA 50"].iloc[-1], 175.5)
        self.assertEqual(rsi, 100)
        self.assertAlmostEqual(change, 100*20/180)
        self.assertEqual((score,len(rules)), (100,5))

    def test_down(self):
        self.assertEqual(technical(series(range(200,0,-1)))[1:4:2], (0,0))

    def test_flat(self):
        self.assertEqual(technical(series([12]*200))[1:4:2], (50,50))

    def test_short(self):
        _, rsi, change, score, _ = technical(series([12]*14))
        self.assertIsNone(rsi)
        self.assertIsNone(change)
        self.assertIsNone(score)

    def test_csv_cleaning(self):
        s = read_csv(StringIO("Date,Close\n2026-10-02,12.3\n2026-10-01,12\n2026-10-02,12.4\nbad,19\n2026-10-05,-1\n"))
        self.assertEqual(s.tolist(), [12,12.4])

    def test_invalid_csv(self):
        with self.assertRaises(ValueError):
            read_csv(StringIO("Date,Price\n2026-10-02,12.3\n"))

class SearchTests(unittest.TestCase):
    def test_exact_etf_and_isin_work_without_network(self):
        with patch("yfinance.Search") as remote:
            for query in ("WEBN", "webn.de", "IE0003XJA0J9"):
                self.assertEqual(search(query), [WEBN])
            remote.assert_not_called()

    def test_name_returns_only_stocks_and_etfs(self):
        quotes = [{"symbol": "BMW.DE", "longname": "BMW AG", "exchDisp": "XETRA", "quoteType": "EQUITY"},
                  {"symbol": "QQQ", "quoteType": "ETF"}, {"symbol": "ABC", "quoteType": "MUTUALFUND"},
                  {"symbol": "INVALID/SYMBOL", "quoteType": "EQUITY"}]
        with patch("yfinance.Search", return_value=SimpleNamespace(quotes=quotes)):
            self.assertEqual([x.symbol for x in search("BMW")], ["BMW.DE", "QQQ"])

    def test_local_name_search_survives_outage(self):
        with patch("yfinance.Search", side_effect=RuntimeError):
            self.assertEqual(search("Amundi Prime"), [WEBN])
            self.assertEqual(search("Microsoft"), [MSFT])

class DashboardTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict("os.environ", {"ETF_DATA_MODE": "live"})
        env.start()
        self.addCleanup(env.stop)

    def test_demo_default_works_without_yahoo(self):
        with patch.dict(environ), patch("yfinance.Search") as search_remote, patch("webn.market_history") as market:
            environ.pop("ETF_DATA_MODE", None)
            app = self.app()
            self.assertIn("sintētiskas", app.info[0].value)
            app.text_input[0].set_value("Microsoft")
            app.button[0].click().run()
            self.assertIn("MSFT", app.radio[0].options[0])
            app.button[1].click().run()
            self.assertFalse(app.exception)
            self.assertEqual(len(app.tabs), 3)
            self.assertTrue(app.metric[0].value.endswith("USD"))
            self.assertFalse(app.file_uploader)
            app.button[1].click().run()
            self.assertFalse(app.exception)
            search_remote.assert_not_called()
            market.assert_not_called()

    def app(self):
        return AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=20).run()

    def test_search_select_tabs_and_refresh(self):
        with patch("webn.market_history", return_value=(series(range(1,251)), "EUR")) as fetch:
            app = self.app()
            self.assertFalse(app.exception)
            self.assertEqual(len(app.tabs),0)
            fetch.assert_not_called()
            app.text_input[0].set_value("WEBN")
            app.button[0].click().run()
            self.assertFalse(app.exception)
            self.assertIn("Xetra", app.radio[0].options[0])
            self.assertEqual(len(app.tabs),0)
            fetch.assert_not_called()
            app.button[1].click().run()
            self.assertFalse(app.exception)
            fetch.assert_called_once_with("WEBN.DE", "EUR")
            self.assertEqual(len(app.tabs),3)
            self.assertEqual(app.metric[0].value, "250,00 EUR")
            self.assertEqual(app.get("progress")[0].proto.value,100)
            app.run()
            self.assertEqual(fetch.call_count,1)
            app.button[1].click().run()
            self.assertEqual(fetch.call_count,2)
            fetch.side_effect = RuntimeError("testa tīkla kļūda")
            app.button[1].click().run()
            self.assertEqual(len(app.error),1)
            self.assertEqual(app.metric[0].value,"250,00 EUR")
            app.button[0].click().run()
            self.assertEqual(len(app.tabs),0)
            self.assertEqual(len(app.metric),0)
            app.button[2].click().run()
            fetch.assert_called_with("MSFT","USD")
            self.assertEqual(len(app.metric),0)

    def test_csv_missing(self):
        with patch("webn.market_history", return_value=(series([12]*210), "EUR")):
            app = self.app()
            app.button[1].click().run()
            app.radio[0].set_value("CSV fails").run()
            app.button[1].click().run()
            self.assertIn("pievieno CSV",app.error[0].value)

    def test_empty_and_no_result(self):
        app = self.app()
        app.button[0].click().run()
        self.assertIn("Ievadi",app.warning[0].value)
        with patch("instruments.search", return_value=[]):
            app.text_input[0].set_value("xxyy")
            app.button[0].click().run()
        self.assertIn("Nekas nav atrasts",app.info[0].value)
        self.assertFalse(app.tabs)

if __name__ == "__main__":
    unittest.main()
