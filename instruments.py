"""Local catalogue and ranked lookup of individual exchange listings."""
from dataclasses import dataclass
import json
from pathlib import Path
import re
import unicodedata

MIN_QUERY_LENGTH = 3
SEED_CATALOG_PATH = Path(__file__).with_name("catalog-2026-12-09.json")
SEC_CATALOG_PATTERN = "catalog-????-??-??-sec.json"

YAHOO_EXCHANGES = {
    "Nasdaq": ("NMS", "NGM", "NCM"),
    "NYSE": ("NYQ",),
    "NYSE Arca": ("PCX",),
    "Xetra": ("GER",),
}
TRADINGVIEW_EXCHANGES = {"Nasdaq": "NASDAQ", "NYSE": "NYSE"}
TRADINGVIEW_EXCEPTIONS = {
    ("WEBN", "Xetra", "EUR", "IE0003XJA0J9"): "XETR:WEBN",
    ("WEBQ", "Xetra", "USD", "IE0003XJA0J9"): "XETR:WEBQ",
    ("BRK-B", "NYSE", None, None): "NYSE:BRK.B",
}


@dataclass(frozen=True)
class Instrument:
    symbol: str
    name: str
    exchange: str
    kind: str | None = None
    currency: str | None = None
    yahoo_symbol: str | None = None
    isin: str | None = None
    demo: bool = False

    @property
    def listing_id(self):
        return f"{self.exchange}:{self.symbol}:{self.currency or ''}"

    @property
    def display_name(self):
        return re.sub(r"([\\`*_\[\]<>!~$])", r"\\\1", self.name)

    @property
    def label(self):
        details = [self.exchange]
        if self.currency:
            details.append(self.currency)
        if self.kind is None:
            details.append("Tips neapstiprināts")
            if self.currency is None:
                details.append("Valūta neapstiprināta")
        return f"{self.display_name} ({self.symbol}) · {' · '.join(details)}"


CATALOG_PATH = max(SEED_CATALOG_PATH.parent.glob(SEC_CATALOG_PATTERN), default=SEED_CATALOG_PATH)
_catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
CATALOG_DATE = _catalog.get("sec_import", {}).get("imported_on", _catalog["verified_on"])
CATALOG = tuple(Instrument(**row) for row in _catalog["listings"])
WEBN = next(item for item in CATALOG if item.yahoo_symbol == "WEBN.DE")
MSFT = next(item for item in CATALOG if item.yahoo_symbol == "MSFT")


def automatic_tradingview_symbol(item: Instrument) -> str | None:
    market = TRADINGVIEW_EXCHANGES.get(item.exchange)
    if market and re.fullmatch(r"[A-Z]{1,5}", item.symbol):
        return f"{market}:{item.symbol}"
    return None


def tradingview_symbol(item: Instrument) -> str | None:
    key = (item.symbol, item.exchange, item.currency, item.isin)
    return TRADINGVIEW_EXCEPTIONS.get(key) or automatic_tradingview_symbol(item)


def normalized(value):
    folded = unicodedata.normalize("NFKD", value.casefold())
    return " ".join("".join(char for char in folded if not unicodedata.combining(char)).split())


def search_exact_symbol(query):
    key = query.strip().casefold()
    return [item for item in CATALOG if item.symbol.casefold() == key] if key else []


def search(query):
    if len(query.strip()) < MIN_QUERY_LENGTH:
        return []

    key = normalized(query)
    words = key.split()
    if not words:
        return []

    exact, prefixes, names = [], [], []
    for item in CATALOG:
        symbol = normalized(item.symbol)
        yahoo_symbol = normalized(item.yahoo_symbol or "")
        if key in (symbol, yahoo_symbol, (item.isin or "").casefold()):
            exact.append(item)
        elif symbol.startswith(key) or yahoo_symbol.startswith(key):
            prefixes.append(item)
        elif all(word in normalized(item.name) for word in words):
            names.append(item)
    return exact + prefixes + names
