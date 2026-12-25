"""Model against market, on live quotes. Prices are the middle between bid and ask."""
from __future__ import annotations
import csv, pathlib
import numpy as np, pandas as pd
from pricing import implied_vol, price

WINDOW, FIELDS = 60, ["date", "ticker", "expiry", "implied", "past", "skew", "gap", "quotes"]


def past_vol(closes: pd.Series, window=WINDOW) -> float:
    return float(np.log(closes).diff().dropna().tail(window).std() * 252 ** .5)


def clean(chain: pd.DataFrame, spot: float) -> pd.DataFrame:
    """Two-sided quotes, not too wide, within a quarter of the share price."""
    c = chain.assign(mid=(chain["bid"] + chain["ask"]) / 2); ok = (c["bid"] > 0) & (c["ask"] >= c["bid"]) & ((c["ask"] - c["bid"]) / c["mid"] <= .5) & ((c["strike"] / spot - 1).abs() <= .25); return c[ok].sort_values("strike")


def forward(c: pd.DataFrame, spot: float, T: float, r: float) -> float:
    """The forward price hidden in calls and puts with the same strike. It takes dividends into account without having to guess them."""
    p = c.pivot_table(index="strike", columns="kind", values="mid"); p = p.dropna() if {"call", "put"} <= set(p.columns) else p.iloc[:0]; near = p[(p.index / spot - 1).to_series().abs().values <= .1] if len(p) else p
    if not len(near): return spot * np.exp(r * T)
    near = near.iloc[np.argsort(np.abs(near.index.values - spot))[:5]]; return float(np.median(near.index.values + np.exp(r * T) * (near["call"] - near["put"])))


def study(bank, day: pd.Timestamp, r: float) -> dict | None:
    """Implied volatility at each strike, next to the model fed with the volatility of the last sixty days."""
    T = (bank.expiry - day).days / 365.25; c = clean(bank.chain, bank.spot)
    if T <= 0 or not len(c): return None
    F = forward(c, bank.spot, T, r); S = F * np.exp(-r * T); v = past_vol(bank.closes); c = c[((c["kind"] == "put") & (c["strike"] < F)) | ((c["kind"] == "call") & (c["strike"] >= F))].copy()
    c["implied"] = [implied_vol(m, S, k, T, r, t) for m, k, t in zip(c["mid"], c["strike"], c["kind"])]; c["model"] = [float(price(S, k, T, r, v, t)) for k, t in zip(c["strike"], c["kind"])]; c = c.dropna(subset=["implied"]); c["implied"] = c["implied"].astype(float); c["money"] = c["strike"] / F
    if len(c) < 4 or not (c["money"].min() < 1 <= c["money"].max()): return None
    at = lambda m: float(np.interp(m, c["money"], c["implied"])); lo, hi = max(.9, c["money"].min()), min(1.1, c["money"].max())
    return {"ticker": bank.ticker, "name": bank.name, "spot": bank.spot, "S": S, "F": F, "T": T, "days": (bank.expiry - day).days, "expiry": bank.expiry, "past": v, "implied": at(1), "skew": at(lo) - at(hi), "gap": float((c["model"] / c["mid"] - 1).abs().median()), "quotes": c}


def record(path: pathlib.Path, day: pd.Timestamp, rows: list[dict]) -> pd.DataFrame:
    """Adds today to the diary, one line for each bank. Running it twice on the same day replaces the lines."""
    new = pd.DataFrame([{"date": f"{day:%Y-%m-%d}", "ticker": x["ticker"], "expiry": f"{x['expiry']:%Y-%m-%d}", **{k: round(x[k], 4) for k in ("implied", "past", "skew", "gap")}, "quotes": len(x["quotes"])} for x in rows], columns=FIELDS)
    old = pd.read_csv(path) if path.exists() else new.iloc[:0]; d = pd.concat([old[old["date"] != f"{day:%Y-%m-%d}"], new], ignore_index=True).sort_values(["date", "ticker"]); path.parent.mkdir(parents=True, exist_ok=True); d.to_csv(path, index=False, quoting=csv.QUOTE_MINIMAL); return d


def outcomes(diary: pd.DataFrame, closes: dict, day: pd.Timestamp) -> pd.DataFrame:
    """For options that have expired since: what the market feared next to what happened."""
    out = []
    for x in diary.itertuples():
        a, b = pd.Timestamp(x.date), pd.Timestamp(x.expiry); s = closes.get(x.ticker)
        if s is None or b >= day or s.index[0] > a: continue
        r = np.log(s[(s.index >= a) & (s.index <= b)]).diff().dropna()
        if len(r) >= 15: out.append({"date": a, "ticker": x.ticker, "implied": x.implied, "happened": float(r.std() * 252 ** .5)})
    return pd.DataFrame(out, columns=["date", "ticker", "implied", "happened"])
