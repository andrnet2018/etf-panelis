from builtins import __import__ as original_import
from pathlib import Path
from socket import socket
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from instruments import CATALOG, WEBN, search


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
        self.assertIn("Cenu dati šajā vietnē netiek rādīti.", [caption.value for caption in app.caption])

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
            self.assertEqual(len(CATALOG), 7593)
            self.assertIn("Kataloga datums 2026-12-09 · 7 593 kotējumi", [caption.value for caption in app.caption])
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
            self.assertFalse(app.link_button)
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
        self.assertFalse(app.link_button)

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
