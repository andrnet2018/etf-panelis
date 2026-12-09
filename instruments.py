"""Local catalogue and ranked lookup of individual exchange listings."""
from dataclasses import dataclass
import json
from pathlib import Path
import unicodedata

MIN_QUERY_LENGTH = 3

YAHOO_EXCHANGES = {
    "Nasdaq": ("NMS", "NGM", "NCM"),
    "NYSE": ("NYQ",),
    "NYSE Arca": ("PCX",),
    "Xetra": ("GER",),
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
    def label(self):
        currency = f" · {self.currency}" if self.currency else ""
        return f"{self.name} ({self.symbol}) · {self.exchange}{currency}"


CATALOG_PATH = Path(__file__).with_name("catalog-2026-12-09.json")
CATALOG = tuple(Instrument(**row) for row in json.loads(CATALOG_PATH.read_text(encoding="utf-8"))["listings"])
WEBN = next(item for item in CATALOG if item.yahoo_symbol == "WEBN.DE")
MSFT = next(item for item in CATALOG if item.yahoo_symbol == "MSFT")


def normalized(value):
    folded = unicodedata.normalize("NFKD", value.casefold())
    return " ".join("".join(char for char in folded if not unicodedata.combining(char)).split())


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
