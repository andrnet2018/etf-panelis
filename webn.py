"""WEBN market-data loading and reproducible technical calculations."""
from datetime import datetime
from zoneinfo import ZoneInfo
import math
import pandas as pd

SYMBOL = "WEBN.DE"
ISIN = "IE0003XJA0J9"

def clean_close(series):
    """Return one positive finite close per date, sorted oldest first."""
    if not isinstance(series, pd.Series):
        raise ValueError("Nav nolasāma slēgšanas cenu kolonna.")
    dates = pd.DatetimeIndex(pd.to_datetime(series.index, format="mixed", errors="coerce"))
    if dates.tz is not None:
        dates = dates.tz_localize(None)
    close = pd.Series(pd.to_numeric(series, errors="coerce").to_numpy(dtype=float), index=dates.normalize(), name="Slēgšana")
    close = close[close.index.notna() & close.map(lambda x: math.isfinite(x) and x > 0)]
    close = close[~close.index.duplicated(keep="last")].sort_index()
    if close.empty:
        raise ValueError("Nav derīgu dienas slēgšanas cenu.")
    return close

def read_csv(file):
    df = pd.read_csv(file, dtype={"Date":str})
    if not {"Date", "Close"}.issubset(df.columns):
        raise ValueError("CSV vajag kolonnas Date un Close.")
    return clean_close(df.set_index("Date")["Close"])

def market_history(symbol=SYMBOL, expected_currency="EUR", *, expected_exchanges=()):
    import yfinance as yf
    ticker = yf.Ticker(symbol)
    frame = ticker.history(period="1y", interval="1d", auto_adjust=False, timeout=9, raise_errors=True)
    metadata = ticker.get_history_metadata()
    currency = metadata.get("currency")
    if (metadata.get("symbol") != symbol or not currency
            or (expected_currency and currency != expected_currency)):
        raise ValueError("Avots neatgrieza gaidīto simbolu vai valūtu.")
    if expected_exchanges and metadata.get("exchangeName") not in expected_exchanges:
        raise ValueError("Avots neatgrieza gaidīto biržu.")
    if "Close" not in frame:
        raise ValueError("Avots neatgrieza slēgšanas cenas.")
    close = clean_close(frame["Close"])
    # Do not let a partial current-day quote enter the score.
    today = pd.Timestamp(datetime.now(ZoneInfo(metadata.get("exchangeTimezoneName") or "UTC")).date())
    close = close[close.index < today]
    if close.empty:
        raise ValueError("Nav iepriekšējo dienu kotējumu.")
    return close, currency

def rsi14(close):
    changes = close.diff().dropna()
    if len(changes) < 14:
        return None
    gain = changes.clip(lower=0)
    loss = -changes.clip(upper=0)
    avg_gain, avg_loss = gain.iloc[:14].mean(), loss.iloc[:14].mean()
    for up, down in zip(gain.iloc[14:], loss.iloc[14:]):
        avg_gain = (avg_gain * 13 + up) / 14
        avg_loss = (avg_loss * 13 + down) / 14
    if avg_loss == 0:
        return 50.0 if avg_gain == 0 else 100.0
    return float(100 - 100 / (1 + avg_gain / avg_loss))

def technical(close):
    close = clean_close(close)
    frame = pd.DataFrame({"Slēgšana": close, "SMA 50": close.rolling(50).mean(), "SMA 200": close.rolling(200).mean()})
    last = frame.iloc[-1]
    ref = close.iloc[-21] if len(close) >= 21 else None
    change = float((close.iloc[-1] / ref - 1) * 100) if ref is not None else None
    rsi = rsi14(close)
    rules = []
    score = None
    if len(close) >= 200:
        assert rsi is not None and change is not None
        rules = [
            ("Slēgšana pret SMA 50", last["Slēgšana"], last["SMA 50"]),
            ("Slēgšana pret SMA 200", last["Slēgšana"], last["SMA 200"]),
            ("SMA 50 pret SMA 200", last["SMA 50"], last["SMA 200"]),
            ("RSI 14 pret 50", rsi, 50.0),
            ("20 sesiju izmaiņa pret 0 %", change, 0.0),
        ]
        rules = [(name, 10 if math.isclose(a,b,abs_tol=1e-10) else 20 if a>b else 0) for name,a,b in rules]
        score = sum(points for _, points in rules)
    return frame, rsi, change, score, rules
