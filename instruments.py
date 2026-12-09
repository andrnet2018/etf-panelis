"""Small offline starter list plus explicit Yahoo Finance search."""
from dataclasses import dataclass
import re
import unicodedata

@dataclass(frozen=True)
class Instrument:
    symbol: str
    name: str
    exchange: str
    kind: str
    currency: str | None = None

    @property
    def label(self):
        kind = "ETF" if self.kind == "ETF" else "Akcija"
        currency = f" / {self.currency}" if self.currency else ""
        return f"{self.name} · {self.symbol} · {kind} · {self.exchange}{currency}"

WEBN = Instrument("WEBN.DE", "Amundi Prime All Country World UCITS ETF Acc", "Xetra", "ETF", "EUR")
MSFT = Instrument("MSFT", "Microsoft Corporation", "Nasdaq", "EQUITY", "USD")
STARTERS = (WEBN, MSFT)

def normalized(value):
    return " ".join(re.sub(r"[^a-z0-9. ]", "", unicodedata.normalize("NFKD", value.casefold())).split())

def search(query, *, offline=False):
    key = normalized(query)
    if not key:
        return []
    matches = {i.symbol: i for i in STARTERS if key == i.symbol.lower() or all(t in normalized(i.name + " " + i.symbol) + (" ie0003xja0j9" if i == WEBN else "") for t in key.split())}
    if offline:
        return list(matches.values())
    import yfinance as yf
    # Keep exact WEBN queries usable even if search is unavailable and prefer the EUR listing.
    if key in {"webn", "webn.de", "ie0003xja0j9"} or any(key == i.symbol.lower() for i in matches.values()):
        return list(matches.values())
    try:
        quotes = yf.Search(query, max_results=10, news_count=0, lists_count=0,
                           include_cb=False, recommended=0, timeout=7).quotes
    except Exception:
        if matches:
            return list(matches.values())
        raise
    for quote in quotes:
        if quote.get("quoteType") not in {"ETF", "EQUITY"}:
            continue
        symbol = str(quote.get("symbol", "")).upper()
        if not re.fullmatch(r"[A-Z0-9][A-Z0-9.=-]{0,29}", symbol):
            continue
        known = next((i for i in STARTERS if i.symbol == symbol), None)
        item = known or Instrument(symbol, quote.get("longname") or quote.get("shortname") or symbol,
                              quote.get("exchDisp") or quote.get("exchange") or "Birža nav norādīta",
                              quote["quoteType"])
        matches.setdefault(symbol, item)
    return list(matches.values())
