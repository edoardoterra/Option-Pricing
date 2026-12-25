import pathlib, sys
import numpy as np, pandas as pd, pytest
sys.path.insert(0, str(pathlib.Path(__file__).parents[1]))
import build as B, market as M, quotes as Q
from pricing import greeks, implied_vol, local_vol, price

def test_textbook_price():                                            # Hull, Options, Futures and Other Derivatives: 4.76 and 0.81
    assert price(42, 40, .5, .10, .20) == pytest.approx(4.76, abs=.005); assert price(42, 40, .5, .10, .20, "put") == pytest.approx(.81, abs=.005)

def test_put_call_parity():
    for K in (15, 24, 35): assert price(24, K, .7, .04, .4) - price(24, K, .7, .04, .4, "put") == pytest.approx(24 - K * np.exp(-.04 * .7))

def test_figures_of_the_first_report():                               # last closes of 2023, strike at the average of the quarter
    for S, K, s, c, p in ((2.6435, 2.542603, .3212, .24, .11), (24.565, 23.888016, .4156, 2.48, 1.57), (62.59, 58.287302, .3107, 6.66, 1.78)):
        assert float(price(S, K, .25, .0398, s)) == pytest.approx(c, abs=.006); assert float(price(S, K, .25, .0398, s, "put")) == pytest.approx(p, abs=.006)

@pytest.mark.parametrize("kind", ["call", "put"])
def test_greeks_match_small_moves(kind):
    a = dict(S=62.6, K=58.3, T=.25, r=.0398, s=.31); g = greeks(**a, kind=kind); f = lambda **c: float(price(**{**a, **c}, kind=kind))
    assert g["delta"] == pytest.approx((f(S=62.61) - f(S=62.59)) / .02, rel=1e-4); assert g["gamma"] == pytest.approx((f(S=62.7) - 2 * f() + f(S=62.5)) / .01, rel=1e-3)
    assert g["vega"] == pytest.approx((f(s=.3101) - f(s=.3099)) / .02, rel=1e-4); assert g["theta"] == pytest.approx((f(T=.2499) - f(T=.2501)) / .0002 / 365, rel=1e-3); assert g["rho"] == pytest.approx((f(r=.0399) - f(r=.0397)) / .02, rel=1e-3)

def test_implied_vol_comes_back_everywhere():                         # Newton's method used to run away here and print 1,000%
    for K in np.linspace(50, 75, 26):
        for T in (.1, .5, 2):
            v = implied_vol(float(price(62.59, K, T, .0398, .3107)), 62.59, K, T, .0398); assert v == pytest.approx(.3107, abs=1e-4)

def test_impossible_prices_have_no_implied_vol():
    assert implied_vol(1.0, 62.59, 50, .1, .0398) is None and implied_vol(70, 62.59, 50, .1, .0398) is None

def test_local_vol_is_flat_when_volatility_is():                      # without the rate term it gave 44% to 48% here
    for K in (20, 24.565, 29):
        for T in (.25, 1, 2): assert local_vol(lambda k, t: price(24.565, k, t, .0398, .4156), K, T, .0398) == pytest.approx(.4156, abs=5e-4)

DAY = pd.Timestamp("2026-12-23"); T = 58 / 365.25; EXP = DAY + pd.Timedelta(days=58)
smile = lambda m: .30 - .25 * (m - 1) + .4 * (m - 1) ** 2

def bank(ticker="SAN", spot=12.0, dividend=.05, seed=1, noise=0.0):
    """A chain with a known smile and a dividend that the program is not told about."""
    rng = np.random.default_rng(seed); S = spot * np.exp(-dividend * T); F = S * np.exp(.04 * T); rows = []
    for k in np.round(np.linspace(.75, 1.25, 21) * spot, 2):
        for kind in ("call", "put"):
            m = float(price(S, k, T, .04, smile(k / F), kind)) * (1 + noise * rng.normal()); rows.append({"strike": k, "kind": kind, "bid": m * .99, "ask": m * 1.01})
    d = pd.bdate_range(end=DAY, periods=252); return Q.Bank(ticker, Q.BANKS[ticker], spot, pd.Series(spot * np.exp(np.cumsum(rng.normal(0, .22 / 252 ** .5, 252))), index=d), EXP, pd.DataFrame(rows)), F

def test_the_dividend_is_found_without_being_told():
    b, F = bank(); assert M.forward(M.clean(b.chain, b.spot), b.spot, T, .04) == pytest.approx(F, rel=1e-3)

def test_the_smile_comes_back():
    b, F = bank(); x = M.study(b, DAY, .04); assert x["implied"] == pytest.approx(.30, abs=.002) and x["skew"] == pytest.approx(smile(.9) - smile(1.1), abs=.004); assert np.allclose(x["quotes"]["implied"], smile(x["quotes"]["strike"] / F), atol=.004)

def test_bad_quotes_are_left_out():
    b, _ = bank(); c = b.chain.copy(); c.loc[0, "bid"] = 0; c.loc[1, ["bid", "ask"]] = [1, 9]; c.loc[2, ["bid", "ask"]] = [2, 1]; assert len(M.clean(c, b.spot)) == len(M.clean(b.chain, b.spot)) - 3

def test_one_line_a_day_in_the_diary(tmp_path):
    x = M.study(bank()[0], DAY, .04); f = tmp_path / "data" / "diary.csv"; M.record(f, DAY, [x]); M.record(f, DAY, [x]); d = M.record(f, DAY + pd.Timedelta(days=1), [x]); assert len(d) == 2 and list(d.columns) == M.FIELDS

def test_expired_options_get_their_outcome():
    s = pd.Series(np.exp(np.cumsum(np.random.default_rng(2).normal(0, .20 / 252 ** .5, 250))), index=pd.bdate_range(end=DAY, periods=250)); d = pd.DataFrame([{"date": "2026-06-01", "ticker": "SAN", "expiry": "2026-08-21", "implied": .3}, {"date": "2026-12-01", "ticker": "SAN", "expiry": "2027-02-19", "implied": .3}])
    o = M.outcomes(d, {"SAN": s}, DAY); assert len(o) == 1 and .13 < o["happened"].iloc[0] < .27

def test_the_page_is_written_from_live_quotes(tmp_path, monkeypatch):
    snap = Q.Snapshot(DAY, .04, [bank(t, 10 + 5 * i, seed=i, noise=.01)[0] for i, t in enumerate(Q.BANKS)]); monkeypatch.setattr(Q, "fetch", lambda: snap); monkeypatch.setattr(B, "HERE", tmp_path); B.main(); h = (tmp_path / "index.html").read_text().split("</style>")[1]
    assert "23 December 2026" in h and "for every bank" in h and "insurance against a fall" in h and "nan" not in h.lower().replace("finance", "") and (tmp_path / "data" / "diary.csv").exists()

class FakeTicker:
    """Answers with the same shapes as yfinance."""
    def __init__(self, t): self.t = t; self.options = ("2027-01-02", "2027-02-19", "2027-06-18")
    def history(self, period, auto_adjust=True): i = pd.date_range("2026-01-02", DAY, freq="B", tz="America/New_York"); return pd.DataFrame({"Close": np.full(len(i), 3.9 if self.t == "^IRX" else 12.0) * (1 + .001 * (np.arange(len(i)) % 3))}, index=i)
    def option_chain(self, e):
        if self.t == "UBS": raise ValueError("no chain")
        c = bank()[0].chain; f = lambda k: c[c.kind == k].drop(columns="kind").assign(lastPrice=1.0, volume=10, impliedVolatility=.3); return type("O", (), {"calls": f("call"), "puts": f("put"), "underlying": {"regularMarketPrice": 12.0}})()

def test_download_reads_what_yahoo_sends(monkeypatch):
    import yfinance; monkeypatch.setattr(yfinance, "Ticker", FakeTicker); s = Q.fetch(DAY); assert [b.ticker for b in s.banks] == ["SAN", "BBVA", "ING", "DB", "BCS"] and s.rate == pytest.approx(.039, abs=.001) and s.banks[0].expiry == pd.Timestamp("2027-02-19")
    monkeypatch.setattr(FakeTicker, "option_chain", lambda s, e: 1 / 0)
    with pytest.raises(SystemExit, match="nothing was written"): Q.fetch(DAY)

def test_a_holiday_changes_nothing(tmp_path, monkeypatch):
    import yfinance; monkeypatch.setattr(yfinance, "Ticker", FakeTicker)
    with pytest.raises(Q.Closed): Q.fetch(DAY + pd.Timedelta(days=2))
    monkeypatch.setattr(Q, "fetch", lambda: (_ for _ in ()).throw(Q.Closed())); monkeypatch.setattr(B, "HERE", tmp_path); B.main(); assert not (tmp_path / "index.html").exists()
