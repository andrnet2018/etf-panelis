from io import StringIO
from os import environ
from pathlib import Path
import unittest
from unittest.mock import patch
import pandas as pd
from streamlit.testing.v1 import AppTest
from webn import market_history, read_csv, technical
from instruments import CATALOG, WEBN, MSFT, Instrument, search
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
    def test_local_search_is_case_insensitive_and_keeps_listings_separate(self):
        expected = [("WEBN", "Xetra"), ("WEBN", "Euronext Milan"), ("WEBQ", "Xetra")]
        web_results = search("web")
        self.assertEqual([(i.symbol, i.exchange) for i in web_results[:3]], expected)
        for query in ("WEB", "  WeB  "):
            self.assertEqual(search(query), web_results)
        for query in ("Amundi Prime", "IE0003XJA0J9"):
            with self.subTest(query=query):
                self.assertEqual([(i.symbol, i.exchange) for i in search(query)], expected)
        self.assertEqual(search("webn.de"), [WEBN])
        self.assertEqual(search("Microsoft"), [MSFT])
        self.assertEqual(len({i.listing_id for i in CATALOG}), len(CATALOG))

    def test_exact_symbol_then_prefix_then_name(self):
        results = (
            Instrument("XYZ", "Web example", "Test"),
            Instrument("WEBN", "A fund", "Test"),
            Instrument("WEB", "B fund", "Test"),
        )
        with patch("instruments.CATALOG", results):
            self.assertEqual(search("WeB"), list(reversed(results)))

    def test_price_provider_exchange_must_match_the_selected_listing(self):
        ticker = SimpleNamespace(history=lambda **kwargs: series([12]).to_frame("Close"),
                                 get_history_metadata=lambda: {"symbol": "WEBN.DE", "currency": "EUR", "exchangeName": "MIL"})
        with patch("yfinance.Ticker", return_value=ticker), self.assertRaisesRegex(ValueError, "gaidīto biržu"):
            market_history("WEBN.DE", "EUR", expected_exchanges=("GER",))

class DashboardTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict("os.environ", {"ETF_DATA_MODE": "live"})
        env.start()
        self.addCleanup(env.stop)

    def search(self, app, query):
        app.text_input(key="instrument_query").set_value(query).run()
        self.assertFalse(app.exception)

    def open_result(self, app):
        self.match_buttons(app)[0].click().run()
        self.assertFalse(app.exception)

    def return_home(self, app):
        next(button for button in app.button if button.label == "← Meklēt citu instrumentu").click().run()
        self.assertFalse(app.exception)

    def recent_buttons(self, app):
        return [button for button in app.button if button.key and button.key.startswith("recent:")]

    def match_buttons(self, app):
        return [button for button in app.button if button.key and button.key.startswith("match:")]

    def test_empty_homepage(self):
        with patch.dict(environ):
            environ.pop("ETF_DATA_MODE", None)
            app = self.app()
        self.assertFalse(app.exception)
        self.assertEqual([title.value for title in app.title], ["Akciju un ETF panelis"])
        self.assertIn("Meklē pēc nosaukuma vai biržas simbola.", [text.value for text in app.markdown])
        self.assertEqual([heading.value for heading in app.subheader], ["Nesen skatītie"])
        self.assertEqual([caption.value for caption in app.caption], ["Vēl nav skatītu instrumentu"])
        self.assertFalse(app.button)
        self.assertFalse(app.info)
        self.assertFalse(app.tabs)

    def test_demo_default_works_without_yahoo(self):
        with patch.dict(environ), patch("yfinance.Search") as search_remote, patch("webn.market_history") as market:
            environ.pop("ETF_DATA_MODE", None)
            app = self.app()
            self.search(app, "Microsoft")
            self.assertEqual(self.match_buttons(app)[0].label, MSFT.label)
            self.open_result(app)
            self.assertEqual(len(app.tabs), 3)
            self.assertTrue(app.metric[0].value.endswith("USD"))
            self.assertTrue(any("Sintētiski dati — nav tirgus cenas" in caption.value for caption in app.caption))
            self.assertFalse(app.file_uploader)
            app.button[1].click().run()
            self.assertFalse(app.exception)
            search_remote.assert_not_called()
            market.assert_not_called()

    def app(self):
        return AppTest.from_file(str(Path(__file__).with_name("app_local.py")), default_timeout=20).run()

    def test_recent_instruments_reopen_and_move_to_front_without_duplicates(self):
        with patch.dict(environ):
            environ.pop("ETF_DATA_MODE", None)
            app = self.app()
            for query, instrument in (("WEBN", WEBN), ("Microsoft", MSFT)):
                self.search(app, query)
                self.open_result(app)
                self.assertEqual(app.title[0].value, instrument.symbol)
                self.return_home(app)

            self.assertEqual([button.label for button in self.recent_buttons(app)], [MSFT.label, WEBN.label])
            app.button(key=f"recent:{WEBN.listing_id}").click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.title[0].value, WEBN.symbol)
            self.assertTrue(app.metric[0].value.endswith("EUR"))
            self.return_home(app)
            self.assertEqual([button.label for button in self.recent_buttons(app)], [WEBN.label, MSFT.label])

            self.search(app, "WEBN")
            self.open_result(app)
            self.return_home(app)
            self.assertEqual([button.label for button in self.recent_buttons(app)], [WEBN.label, MSFT.label])
            self.assertFalse(self.recent_buttons(self.app()))

    def test_recent_instruments_keep_only_the_latest_four(self):
        instruments = {f"TEST{i}": Instrument(f"TEST{i}", f"Instrument {i}", "Test", "EQUITY", "EUR")
                       for i in range(5)}
        with patch("instruments.CATALOG", tuple(instruments.values())):
            app = self.app()
            for symbol in instruments:
                self.search(app, symbol)
                self.open_result(app)
                self.return_home(app)

        self.assertEqual([button.label for button in self.recent_buttons(app)], [
            instruments[symbol].label for symbol in ("TEST4", "TEST3", "TEST2", "TEST1")
        ])
        self.assertEqual([item.symbol for item in app.session_state["recent_instruments"]], [
            "TEST4", "TEST3", "TEST2", "TEST1",
        ])

    def test_search_select_tabs_and_refresh(self):
        with patch("webn.market_history", return_value=(series(range(1,251)), "EUR")) as fetch:
            app = self.app()
            self.assertFalse(app.exception)
            self.assertEqual(len(app.tabs),0)
            fetch.assert_not_called()
            self.search(app, "WEBN")
            self.assertEqual(self.match_buttons(app)[0].label, WEBN.label)
            self.assertEqual(len(app.tabs),0)
            fetch.assert_not_called()
            self.open_result(app)
            fetch.assert_called_once_with("WEBN.DE", "EUR", expected_exchanges=("GER",))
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
            self.search(app, "Microsoft")
            self.open_result(app)
            fetch.assert_called_with("MSFT", "USD", expected_exchanges=("NMS", "NGM", "NCM"))
            self.assertEqual(len(app.metric),0)

    def test_csv_missing(self):
        with patch("webn.market_history", return_value=(series([12]*210), "EUR")):
            app = self.app()
            self.search(app, "WEBN")
            self.open_result(app)
            app.radio[0].set_value("CSV fails").run()
            app.button[1].click().run()
            self.assertIn("pievieno CSV",app.error[0].value)

    def test_empty_and_no_result(self):
        app = self.app()
        with patch("instruments.search") as lookup:
            for query in ("", "w", "  wE  "):
                self.search(app, query)
                self.assertFalse(self.match_buttons(app))
                self.assertFalse(app.info)
            lookup.assert_not_called()
        self.search(app, "xxyy")
        self.assertIn("Nekas nav atrasts",app.info[0].value)
        self.assertFalse(app.tabs)

    def test_search_pagination_resets_on_new_query(self):
        app = self.app()
        self.search(app, "ETF")
        first = [button.label for button in self.match_buttons(app)]
        self.assertEqual(len(first), 5)
        app.button(key="more_results").click().run()
        self.assertFalse(app.exception)
        extended = [button.label for button in self.match_buttons(app)]
        self.assertEqual(extended, [item.label for item in search("ETF")[:10]])
        self.assertEqual(extended[:5], first)
        app.button(key="more_results").click().run()
        self.assertEqual([button.label for button in self.match_buttons(app)], [item.label for item in search("ETF")[:15]])
        self.search(app, "WEB")
        self.search(app, "ETF")
        self.assertEqual([button.label for button in self.match_buttons(app)], first)

    def test_same_symbol_on_another_exchange_has_no_synthetic_prices(self):
        with patch.dict(environ), patch("webn.market_history") as market:
            environ.pop("ETF_DATA_MODE", None)
            app = self.app()
            self.search(app, "WEBN")
            self.open_result(app)
            self.assertTrue(app.metric)
            self.return_home(app)
            self.search(app, "WEBN")
            self.match_buttons(app)[1].click().run()
            self.assertFalse(app.exception)
            self.assertIn("ETF · Euronext Milan · EUR", [caption.value for caption in app.caption])
            self.assertIn("Cenu dati nav pieejami", [element.value for element in app.info])
            self.assertFalse(app.metric)
            self.assertFalse(app.get("vega_lite_chart"))
            market.assert_not_called()
            self.return_home(app)
            self.assertEqual([button.label for button in self.recent_buttons(app)], [search("WEBN")[1].label, WEBN.label])

    def test_unverified_sec_listing_has_no_price_source_in_live_mode(self):
        listing = Instrument("TWIN", "Unverified listing", "Nasdaq")
        with patch("instruments.CATALOG", (listing,)), patch("webn.market_history") as market:
            app = self.app()
            self.search(app, "TWIN")
            self.assertIn("Tips neapstiprināts · Valūta neapstiprināta", self.match_buttons(app)[0].label)
            self.open_result(app)
            self.assertIn("Cenu dati nav pieejami", [element.value for element in app.info])
            self.assertFalse(app.metric)
            self.assertFalse(app.file_uploader)
            market.assert_not_called()

if __name__ == "__main__":
    unittest.main()
