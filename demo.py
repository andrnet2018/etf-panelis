"""Reproducible fictional prices for a deployment with no market-data calls."""
from math import sin
import pandas as pd

def demo_history(symbol):
    if symbol == "WEBN.DE":
        base, move, phase = 12.0, .009, 0
    elif symbol == "MSFT":
        base, move, phase = 380.0, .14, 11
    else:
        raise ValueError("Šim instrumentam demonstrācijas datu nav.")
    dates = pd.bdate_range(end="2026-11-30", periods=252)
    prices = [round(base + move * i + base * (.025 * sin((i + phase) / 13) +
               .009 * sin((i + phase) / 4)), 2) for i in range(len(dates))]
    return pd.Series(prices, index=dates, name="Slēgšana")
