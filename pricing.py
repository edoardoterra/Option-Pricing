"""Black-Scholes prices, Greeks, implied volatility and local volatility. Rates and volatilities are fractions, times are years."""
from __future__ import annotations
import numpy as np
from scipy.optimize import brentq
from scipy.stats import norm


def _d(S, K, T, r, s):
    d1 = (np.log(np.asarray(S, float) / K) + (r + 0.5 * np.square(s)) * T) / (s * np.sqrt(T)); return d1, d1 - s * np.sqrt(T)


def price(S, K, T, r, s, kind="call"):
    d1, d2 = _d(S, K, T, r, s); sign = 1 if kind == "call" else -1
    return sign * (S * norm.cdf(sign * d1) - K * np.exp(-r * T) * norm.cdf(sign * d2))


def greeks(S, K, T, r, s, kind="call") -> dict:
    """Vega and rho for one percentage point, theta for one calendar day."""
    d1, d2 = _d(S, K, T, r, s); sign = 1 if kind == "call" else -1; q = K * np.exp(-r * T) * norm.cdf(sign * d2)
    return {"delta": sign * norm.cdf(sign * d1), "gamma": norm.pdf(d1) / (S * s * np.sqrt(T)), "vega": S * norm.pdf(d1) * np.sqrt(T) / 100, "theta": (-S * norm.pdf(d1) * s / (2 * np.sqrt(T)) - sign * r * q) / 365, "rho": sign * T * q / 100}


def implied_vol(value, S, K, T, r, kind="call"):
    """The volatility at which the formula gives `value`. None when no volatility can: the price breaks a no-arbitrage limit."""
    floor = max(0.0, (S - K * np.exp(-r * T)) * (1 if kind == "call" else -1)); cap = S if kind == "call" else K * np.exp(-r * T)
    if not (floor < value < cap) or T <= 0: return None
    f = lambda s: price(S, K, T, r, s, kind) - value
    return brentq(f, 1e-4, 10) if f(1e-4) < 0 < f(10) else None


def local_vol(call, K, T, r, dK=None, dT=1e-3):
    """Dupire's local volatility from any surface of call prices `call(K, T)`, without dividends.

        sigma^2 = (dC/dT + r K dC/dK) / (0.5 K^2 d2C/dK2)

    The term r K dC/dK matters: leaving it out gives a wrong surface as soon as rates are not zero."""
    h = dK or 1e-3 * K; t = (call(K, T + dT) - call(K, T - dT)) / (2 * dT); up, mid, low = call(K + h, T), call(K, T), call(K - h, T)
    first, second = (up - low) / (2 * h), (up - 2 * mid + low) / h ** 2
    return float(np.sqrt((t + r * K * first) / (0.5 * K ** 2 * second)))
