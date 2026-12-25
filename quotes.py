"""Live option quotes of six European banks, from Yahoo Finance: the ones whose shares and options also trade in New York, in dollars."""
from __future__ import annotations
import dataclasses as dc
import pandas as pd

BANKS = {"SAN": "Santander", "BBVA": "BBVA", "ING": "ING", "DB": "Deutsche Bank", "BCS": "Barclays", "UBS": "UBS"}


@dc.dataclass
class Bank:
    ticker: str; name: str; spot: float; closes: pd.Series; expiry: pd.Timestamp; chain: pd.DataFrame    # chain: strike, kind, bid, ask


@dc.dataclass
class Snapshot:
    day: pd.Timestamp; rate: float; banks: list


class Closed(Exception):
    """New York is not trading today."""


def plain(s: pd.Series) -> pd.Series:
    s = s.dropna(); s.index = pd.to_datetime(s.index); s.index = (s.index.tz_localize(None) if s.index.tz is not None else s.index).normalize(); return s


def one_side(d: pd.DataFrame, kind: str) -> pd.DataFrame:
    return d[["strike", "bid", "ask"]].apply(pd.to_numeric, errors="coerce").assign(kind=kind)


def usable(c: pd.DataFrame, spot: float) -> int:
    """Strikes with a real two-sided quote near the price."""
    return int(((c["bid"] > 0) & (c["ask"] >= c["bid"]) & (c["strike"] / spot - 1).abs().lt(.2)).sum())


def fetch(today: pd.Timestamp | None = None) -> Snapshot:
    import yfinance as yf
    today = today or pd.Timestamp.now(tz="America/New_York").tz_localize(None).normalize()
    if plain(yf.Ticker("SPY").history(period="5d")["Close"]).index[-1] != today: raise Closed
    rate = float(plain(yf.Ticker("^IRX").history(period="1mo")["Close"]).iloc[-1]) / 100; out, errors = [], []
    for t, name in BANKS.items():
        try:
            k = yf.Ticker(t); closes = plain(k.history(period="1y", auto_adjust=False)["Close"]); days = sorted((abs((pd.Timestamp(e) - today).days - 60), e) for e in k.options if 25 <= (pd.Timestamp(e) - today).days <= 150); best = None
            for _, e in days[:4]:
                o = k.option_chain(e); spot = float((o.underlying or {}).get("regularMarketPrice") or closes.iloc[-1]); c = pd.concat([one_side(o.calls, "call"), one_side(o.puts, "put")], ignore_index=True); n = usable(c, spot)
                if best is None or n > best[0]: best = (n, Bank(t, name, spot, closes, pd.Timestamp(e), c))
                if n >= 8: break
            if best and best[0] >= 4: out.append(best[1])
            else: errors.append(f"{t}: too few quotes")
        except Exception as e: errors.append(f"{t}: {type(e).__name__}")
    if len(out) < 4: raise SystemExit("Not enough banks with live quotes, nothing was written. " + "; ".join(errors))
    return Snapshot(today, rate, out)
