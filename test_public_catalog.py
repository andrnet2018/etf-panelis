from builtins import __import__ as original_import
from base64 import b64decode
import json
from pathlib import Path
import re
from socket import socket
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from instruments import CATALOG, CATALOG_PATH, WEBN, Instrument, automatic_tradingview_symbol, search, tradingview_symbol


def offline_import(name, *args, **kwargs):
    if name.split(".", 1)[0] in {"app_local", "demo", "webn", "yfinance"}:
        raise AssertionError(f"Private app module imported: {name}")
    return original_import(name, *args, **kwargs)


class PublicCatalogTests(unittest.TestCase):
    def app(self):
        return AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=20)

    def find(self, app, query):
        app.text_input(key="instrument_query").set_value(query).run()
        self.assertFalse(app.exception)

    def open_profile(self, app, listing):
        app.radio(key="profile_listing").set_value(listing).run()
        app.button(key="open_profile").click().run()
        self.assertFalse(app.exception)
        self.assertFalse(app.tabs)
        self.assertFalse(app.metric)
        self.assertFalse(app.file_uploader)
        self.assertFalse(app.get("vega_lite_chart"))
        self.assertFalse(app.get("progress"))
        self.assertIn("Panelis neielādē cenu sērijas un neaprēķina 0–100 punktus.", [c.value for c in app.caption])
        self.assertFalse(app.get("iframe"))

    def test_public_catalog_works_offline_even_with_live_environment_and_url(self):
        original_connect = socket.connect
        external = []

        def connect_loopback_only(sock, address):
            if address[0] not in {"127.0.0.1", "::1"}:
                external.append(address)
                raise AssertionError("Unexpected external connection")
            return original_connect(sock, address)

        with (patch.dict("os.environ", {"ETF_DATA_MODE": "live"}),
              patch("builtins.__import__", side_effect=offline_import),
              patch("socket.getaddrinfo", side_effect=AssertionError("Unexpected DNS lookup")) as dns,
              patch.object(socket, "connect", connect_loopback_only)):
            app = self.app()
            app.query_params["ETF_DATA_MODE"] = "live"
            app.query_params["mode"] = "live"
            app.run()
            self.assertFalse(app.exception)
            snapshot = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
            date = snapshot.get("sec_import", {}).get("imported_on", snapshot["verified_on"])
            count = f"{len(snapshot['listings']):,}".replace(",", " ")
            self.assertEqual(len(CATALOG), len(snapshot["listings"]))
            self.assertIn(f"Kataloga datums {date} · {count} kotējumi", [caption.value for caption in app.caption])
            self.assertIn("Vēl nav skatītu instrumentu", [caption.value for caption in app.caption])
            self.find(app, "  we  ")
            self.assertFalse(app.radio)
            self.find(app, "WeB")
            self.assertTrue(app.button(key="open_profile").disabled)
            milan = next(item for item in search("WEBN") if item.exchange == "Euronext Milan")
            self.assertEqual(app.radio[0].options[:2], [WEBN.label, milan.label])
            self.open_profile(app, WEBN)
            self.assertIn("WEBN · Xetra · EUR · ETF", [caption.value for caption in app.caption])
            self.assertIn("ISIN IE0003XJA0J9", [text.value for text in app.text])
            self.assertEqual(app.link_button[0].url, (
                "https://live.deutsche-boerse.com/etf/amundi-prime-all-country-world-ucits-etf-acc?mic=XETR"
            ))
            app.button(key="back_to_search").click().run()
            self.find(app, "WEBN")
            self.open_profile(app, milan)
            self.assertIn("WEBN · Euronext Milan · EUR · ETF", [caption.value for caption in app.caption])
            self.assertIn("TradingView logrīks šim Milānas kotējumam nav pieejams.", [c.value for c in app.caption])
            self.assertEqual([link.url for link in app.link_button], [
                "https://www.borsaitaliana.it/borsa/etf/scheda/IE0003XJA0J9-ETFP.html?lang=en",
            ])
            app.button(key="back_to_search").click().run()
            self.assertEqual([button.label for button in app.button], [milan.label, WEBN.label])
            app.button(key=f"recent:{WEBN.listing_id}").click().run()
            self.assertFalse(app.exception)
            self.assertIn("WEBN · Xetra · EUR · ETF", [caption.value for caption in app.caption])
            app.button(key="back_to_search").click().run()
            self.assertEqual([button.label for button in app.button], [WEBN.label, milan.label])
        dns.assert_not_called()
        self.assertFalse(external)

    def test_public_profile_labels_unverified_facts(self):
        app = self.app().run()
        self.find(app, "AMD")
        self.open_profile(app, search("AMD")[0])
        self.assertIn("AMD · Nasdaq · Valūta neapstiprināta · Tips neapstiprināts", [c.value for c in app.caption])
        self.assertEqual(app.link_button[0].url, "https://www.tradingview.com/symbols/NASDAQ-AMD/")

    def test_short_symbol_search_requires_a_button_and_only_matches_the_ticker(self):
        app = self.app().run()
        for ticker in ("v", " KO ", "??"):
            with self.subTest(ticker=ticker):
                self.find(app, ticker)
                self.assertFalse(app.radio)
                app.button(key="search_exact_symbol").click().run()
                expected = [item.label for item in CATALOG if item.symbol == ticker.strip().upper()]
                if expected:
                    self.assertEqual(app.radio[0].options, expected)
                else:
                    self.assertFalse(app.radio)
                    self.assertTrue(app.info)
        self.find(app, "WEB")
        self.assertTrue(app.radio)

    def test_more_results_and_new_query_selection(self):
        app = self.app().run()
        self.find(app, "ETF")
        self.assertEqual(len(app.radio[0].options), 5)
        app.button(key="more_results").click().run()
        self.assertEqual(len(app.radio[0].options), 10)
        app.radio(key="profile_listing").set_value(WEBN).run()
        self.assertFalse(app.button(key="open_profile").disabled)
        self.find(app, "Microsoft")
        self.assertIsNone(app.radio[0].value)
        self.assertTrue(app.button(key="open_profile").disabled)

    def test_tradingview_requires_a_click_and_stays_on_the_exact_webn_listing(self):
        app = self.app()
        app.query_params["tvwidgetsymbol"] = "NASDAQ:MSFT"
        app.query_params["symbol"] = "AMEX:SPY"
        app.run()
        self.find(app, "WEBN.DE")
        self.open_profile(app, WEBN)
        self.assertEqual(app.button(key="load_chart").label, "Rādīt TradingView grafiku")
        exchange_url = app.link_button[0].url
        app.button(key="load_chart").click().run()
        self.assertFalse(app.exception)
        self.assertIn("Grafiku nodrošina TradingView. Dati var būt aizkavēti.", [c.value for c in app.caption])
        (frame,) = app.get("iframe")
        settings = self.widget_settings(frame, "advanced-chart")
        self.assertEqual(settings["symbol"], "XETR:WEBN")
        self.assertEqual(settings["interval"], "D")
        self.assertIs(settings["allow_symbol_change"], False)
        self.assertEqual(app.link_button[0].url, exchange_url)
        app.button(key="back_to_search").click().run()
        self.assertFalse(app.get("iframe"))
        for query, listing in (("WEBN", search("WEBN")[1]), ("IVV", search("IVV")[0])):
            self.find(app, query)
            self.open_profile(app, listing)
            self.assertFalse(any(button.key in {"load_chart", "load_technicals"} for button in app.button))
            app.button(key="back_to_search").click().run()
        app.button(key=f"recent:{WEBN.listing_id}").click().run()
        self.assertFalse(app.get("iframe"))
        self.assertEqual(app.link_button[0].url, exchange_url)

    def test_market_mapping_and_verified_exceptions(self):
        self.assertEqual(automatic_tradingview_symbol(Instrument("TSLA", "Tesla", "Nasdaq")), "NASDAQ:TSLA")
        self.assertEqual(automatic_tradingview_symbol(Instrument("KO", "Coca-Cola", "NYSE")), "NYSE:KO")
        self.assertEqual(tradingview_symbol(Instrument("BRK-B", "Berkshire", "NYSE")), "NYSE:BRK.B")
        self.assertEqual(tradingview_symbol(search("WEBQ")[0]), "XETR:WEBQ")
        for listing in (Instrument("TSLA", "Tesla", "OTC"), Instrument("BRK-B", "Berkshire", "Nasdaq"),
                        Instrument("NYSE:KO", "Invalid", "NYSE"), Instrument("WEBN", "Amundi", "Xetra", currency="USD"),
                        search("WEBN")[1]):
            self.assertIsNone(tradingview_symbol(listing))

    def widget_settings(self, frame, widget):
        prefix, encoded = frame.proto.src.split(",", 1)
        self.assertEqual(prefix, "data:text/html;base64")
        html = b64decode(encoded).decode("utf-8")
        script = re.search(r"<script\b[^>]*>(.*?)</script>", html, re.DOTALL)
        self.assertIsNotNone(script)
        assert script is not None
        self.assertIn(f"embed-widget-{widget}.js", html)
        self.assertIn("by TradingView", html)
        return json.loads(script.group(1))

    def test_tradingview_widgets_load_independently_for_verified_listings(self):
        app = self.app()
        app.query_params["tvwidgetsymbol"] = "AMEX:SPY"
        app.run()
        for query, expected, exchange in (("WEBN.DE", "XETR:WEBN", "Xetra"),
                                           ("MSFT", "NASDAQ:MSFT", "Nasdaq"),
                                           ("AAPL", "NASDAQ:AAPL", "Nasdaq"),
                                           ("TSLA", "NASDAQ:TSLA", "Nasdaq")):
            with self.subTest(symbol=expected):
                listing = next(item for item in search(query) if item.exchange == exchange)
                self.find(app, query)
                self.open_profile(app, listing)
                url = f"https://www.tradingview.com/symbols/{expected.replace(':', '-')}/"
                self.assertEqual(app.link_button[-1].url, url)
                self.assertEqual(app.button(key="load_technicals").label, "Rādīt tehnisko analīzi")
                app.button(key="load_technicals").click().run()
                self.assertFalse(app.exception)
                (technicals,) = app.get("iframe")
                settings = self.widget_settings(technicals, "technical-analysis")
                self.assertEqual((settings["symbol"], settings["interval"]), (expected, "1D"))
                self.assertIs(settings["showIntervalTabs"], False)
                self.assertIn("TradingView tehniskais vērtējums, nevis ieguldījumu ieteikums", [c.value for c in app.caption])
                app.button(key="load_chart").click().run()
                self.assertFalse(app.exception)
                chart, technicals = app.get("iframe")
                settings = self.widget_settings(chart, "advanced-chart")
                self.assertEqual((settings["symbol"], settings["interval"]), (expected, "D"))
                self.assertEqual(self.widget_settings(technicals, "technical-analysis")["symbol"], expected)
                self.assertEqual(app.link_button[-1].url, url)
                app.button(key="back_to_search").click().run()
                self.assertFalse(app.get("iframe"))

    def test_tradingview_toggles_preserve_the_other_frame_and_reset_on_profile_change(self):
        app = self.app().run()
        self.find(app, "WEBN.DE")
        self.open_profile(app, WEBN)
        app.button(key="load_chart").click().run()
        self.assertEqual(app.button(key="load_chart").label, "Paslēpt TradingView grafiku")
        self.assertEqual(app.button(key="load_technicals").label, "Rādīt tehnisko analīzi")
        app.button(key="load_technicals").click().run()
        self.assertEqual(app.button(key="load_technicals").label, "Paslēpt tehnisko analīzi")
        chart, technicals = app.get("iframe")

        app.button(key="load_chart").click().run()
        self.assertEqual([frame.proto.src for frame in app.get("iframe")], [technicals.proto.src])
        self.assertEqual(app.button(key="load_chart").label, "Rādīt TradingView grafiku")
        self.assertEqual(app.button(key="load_technicals").label, "Paslēpt tehnisko analīzi")
        app.button(key="load_chart").click().run()
        app.button(key="load_technicals").click().run()
        self.assertEqual([frame.proto.src for frame in app.get("iframe")], [chart.proto.src])
        self.assertEqual(app.button(key="load_chart").label, "Paslēpt TradingView grafiku")
        self.assertEqual(app.button(key="load_technicals").label, "Rādīt tehnisko analīzi")

        app.button(key="load_technicals").click().run()
        app.button(key="back_to_search").click().run()
        self.find(app, "MSFT")
        self.open_profile(app, search("MSFT")[0])
        self.assertEqual(app.button(key="load_chart").label, "Rādīt TradingView grafiku")
        self.assertEqual(app.button(key="load_technicals").label, "Rādīt tehnisko analīzi")
