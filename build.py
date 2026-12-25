"""Builds index.html.

    pip install -r requirements.txt
    python build.py             # live quotes: needs the New York market to be open, or the quotes left at the close
    python build.py --offline   # only the part about the model, on figures from the end of 2023
"""
from __future__ import annotations
import io, pathlib, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from pricing import greeks, implied_vol, local_vol, price

HERE, INK, SOFT, GRID, A, B = pathlib.Path(__file__).parent, "#10201c", "#64736e", "#dfe6e3", "#00806a", "#d8542f"
plt.rcParams.update({"svg.fonttype": "none", "font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans"], "font.size": 12, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False, "axes.edgecolor": GRID, "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID,
                     "axes.axisbelow": True, "xtick.color": SOFT, "ytick.color": SOFT, "ytick.major.size": 0, "xtick.major.size": 0, "text.color": INK, "axes.labelcolor": SOFT})
# Last close of 2023, average close of the quarter (the strike), yearly volatility of daily returns over 2022 and 2023
OLD_BANKS = {"Intesa Sanpaolo": (2.6435, 2.542603, .3212), "UniCredit": (24.565, 23.888016, .4156), "Santander": (3.7795, 3.672008, .3215), "BBVA": (8.226, 8.021778, .3158), "Crédit Agricole": (12.852, 11.891270, .2803), "BNP Paribas": (62.59, 58.287302, .3107)}
OLD_RATE, OLD_T = .0398, .25


def svg(fig):
    b = io.StringIO(); fig.savefig(b, format="svg", bbox_inches="tight", transparent=True); plt.close(fig); t = b.getvalue(); return t[t.index("<svg"):]


def old_local_vol(S, K, T, r, s, e=1e-3):
    """The first version of this project: the same formula without the rate term. Kept to show what it did."""
    c = lambda S, T: price(S, K, T, r, s); return float(np.sqrt(2 * ((c(S, T + e) - c(S, T - e)) / (2 * e)) / (S ** 2 * (c(S + e, T) - 2 * c(S, T) + c(S - e, T)) / e ** 2)))


def months(t): n = round(12 * t); return "one month" if n <= 1 else f"{'two three four five six'.split()[n - 2] if n <= 6 else n} months"
pct = lambda v, d=0: f"{100 * v:.{d}f}%".replace("-", "−")
word = lambda n: "None one two three four five six".split()[n]


def model_part(banks: dict, first: str, rate: float, T: float, when: str, unit: str) -> str:
    """banks: {name: (price of the share without the dividends to come, strike, volatility)}"""
    S, K, s = banks[first]; rows = ""; more = {n: float(price(a, k, T, rate, v + .05) / price(a, k, T, rate, v)) - 1 for n, (a, k, v) in banks.items()}; most, least = max(more, key=more.get), min(more, key=more.get)
    for n, (a, k, v) in banks.items(): rows += f"<tr><td>{n}</td><td>{a:.2f}</td><td>{k:.2f}</td><td>{pct(v)}</td><td>{float(price(a, k, T, rate, v)):.2f}</td><td>{float(price(a, k, T, rate, v, 'put')):.2f}</td><td>+{pct(more[n])}</td></tr>"
    fig, ax = plt.subplots(figsize=(9.6, 3.7)); x = np.linspace(.7 * S, 1.3 * S, 200)
    for t, a in ((1, .35), (.5, .6), (.25, 1)): ax.plot(x, price(x, K, t, rate, s), color=A, alpha=a, lw=2.2, label={1: "One year left", .5: "Six months", .25: "Three months"}[t])
    ax.plot(x, np.maximum(x - K, 0), color=INK, lw=1.6, label="On the last day"); ax.set_xlabel(f"Price of the {first} share, {unit}"); ax.legend(frameon=False); ax.margins(x=.01); one = svg(fig)
    fig, axs = plt.subplots(1, 5, figsize=(9.6, 2.5)); g = greeks(x, K, T, rate, s)
    for ax, (k, t) in zip(axs, {"delta": "Delta", "gamma": "Gamma", "vega": "Vega", "theta": "Theta", "rho": "Rho"}.items()): ax.plot(x, g[k], color=A, lw=2); ax.axvline(K, color=GRID, lw=1); ax.set_title(t, fontsize=12, fontweight="bold", loc="left"); ax.tick_params(labelsize=9); ax.xaxis.set_major_locator(plt.MaxNLocator(3))
    fig.tight_layout(); two = svg(fig)
    ks = np.linspace(.8 * S, 1.2 * S, 60); fig, ax = plt.subplots(figsize=(9.6, 3.4)); old = [100 * old_local_vol(S, k, 1, rate, s) for k in ks]; new = [100 * local_vol(lambda k, t: price(S, k, t, rate, s), k, 1, rate) for k in ks]; ax.plot(ks, old, color=B, lw=2.2, label="First version, rate term missing"); ax.plot(ks, new, color=A, lw=2.2, label="Corrected"); ax.set_ylim(min(new) - 4, max(old) + 5)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%"); ax.set_xlabel(f"Strike, {unit}"); ax.legend(frameon=False); ax.margins(x=.01); three = svg(fig)
    return f"""<section><h2>Five points of volatility move the price by {pct(more[least])} to {pct(more[most])}</h2><p>What the formula says for a call of {months(T)} on each bank, {when}. The last column shows how much more it costs if volatility is five points higher. {most} feels it most. Volatility is the only input that nobody can look up, so this is where model and market part ways.</p><div class="scroll"><table><thead><tr><th>Bank</th><th>Share, {unit}</th><th>Strike, {unit}</th><th>Past volatility</th><th>Call, {unit}</th><th>Put, {unit}</th><th>With 5 points more</th></tr></thead><tbody>{rows}</tbody></table></div></section>
<section><h2>Time is worth most when the outcome is most uncertain</h2><p>The gap between each curve and the black line is what you pay for time. It is widest around the strike, where a small move decides whether the option is worth anything.</p><figure>{one}<figcaption>Value of a {first} call, strike {K:.2f} {unit}</figcaption></figure></section>
<section><h2>The five sensitivities all turn around the strike</h2><p>Delta follows the share, gamma says how fast delta changes, vega answers to volatility, theta is the cost of one day, rho answers to the rate.</p><figure>{two}<figcaption>{first}, against the price of the share. The grey line is the strike</figcaption></figure></section>
<section><h2>A missing term made a flat line look like a pattern</h2><p>Local volatility is worked out from the shape of option prices. When those prices come from a formula with one volatility, {pct(s, 1)} here, the answer must be flat. The first version of this project left out the interest rate and drew a slope from {max(old):.0f}% to {min(old):.0f}% that was not there. Checking a method on a case with a known answer is how the error came out.</p><figure>{three}<figcaption>Local volatility of {first}, one year to expiry</figcaption></figure></section>"""


def market_part(rows: list[dict], done) -> str:
    more = sum(x["implied"] > x["past"] for x in rows); tilt = sum(x["skew"] > .005 for x in rows); gap = float(np.median([x["gap"] for x in rows])); n = len(rows); wide = max(rows, key=lambda x: x["implied"] - x["past"])
    table = "".join(f"<tr><td>{x['name']}</td><td>{x['spot']:.2f}</td><td>{x['days']}</td><td>{pct(x['past'])}</td><td>{pct(x['implied'])}</td><td>{pct(x['gap'])}</td><td>{len(x['quotes'])}</td></tr>" for x in rows)
    fig, axs = plt.subplots(2, 3, figsize=(9.6, 5.4), sharex=True)
    for ax, x in zip(axs.flat, rows): q = x["quotes"]; ax.axhline(100 * x["past"], color=B, lw=1.8, label="Last 60 days"); ax.plot(100 * (q["money"] - 1), 100 * q["implied"], "o-", color=A, ms=4, lw=1.6, label="What the market asks"); ax.set_title(x["name"], fontsize=12, fontweight="bold", loc="left"); ax.set_ylim(0, 1.15 * 100 * max(q["implied"].max(), x["past"])); ax.tick_params(labelsize=9); ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%"); ax.xaxis.set_major_formatter(lambda v, _: f"{v:+.0f}%".replace("-", "−").replace("+0", "0"))
    for ax in axs.flat[n:]: ax.set_axis_off()
    axs.flat[0].legend(frameon=False, fontsize=10, loc="lower left"); fig.tight_layout(); fear = "for every bank" if more == n else f"for {word(more).lower()} banks out of {word(n)}" if more else "for no bank"
    late = ""
    if len(done) >= 30: late = f"""<section><h2>What the market feared came true {pct(float((done['happened'] >= done['implied']).mean()))} of the time</h2><p>This page keeps a diary. Of {len(done)} readings whose options have since expired, the banks then moved more than the market had priced in {int((done['happened'] >= done['implied']).sum())} cases. The market asked for {pct(done['implied'].mean())} on average, and {pct(done['happened'].mean())} happened.</p></section>"""
    return f"""<section><h2>The market asks for more volatility than the last 60 days showed {fear}</h2><p>With the volatility of the recent past, the formula misses the price of a typical option by {pct(gap)}. The widest distance is {wide['name']}: {pct(wide['implied'])} in the options, {pct(wide['past'])} in the share.</p><div class="scroll"><table><thead><tr><th>Bank</th><th>Share, $</th><th>Days to expiry</th><th>Past volatility</th><th>Implied volatility</th><th>Typical miss</th><th>Quotes used</th></tr></thead><tbody>{table}</tbody></table></div></section>
<section><h2>{'One volatility is not enough: insurance against a fall costs extra' if tilt > n / 2 else 'Today strikes above and below cost about the same volatility'}</h2><p>If the formula were right, every dot would sit on one flat line. {f'For {word(tilt).lower()} banks out of {word(n)} the dots rise on the left: those who want protection from a fall pay more than the formula allows.' if tilt else 'Today no bank shows a clear slope.'}</p><figure>{svg(fig)}<figcaption>Implied volatility by strike. Zero is the forward price of the share</figcaption></figure></section>{late}"""


CSS = """*{box-sizing:border-box}body{margin:0;color:#10201c;background:#fff;font:18px/1.55 "Helvetica Neue",Arial,sans-serif}main{max-width:1020px;margin:0 auto;padding:0 24px 80px}header{padding:72px 0 34px;border-bottom:3px solid #00806a}h1{font-size:clamp(36px,6vw,64px);line-height:1.03;letter-spacing:-.035em;margin:0;max-width:15em;text-wrap:balance}header p{font-size:21px;max-width:36em;margin:20px 0 0}section{padding:56px 0 0}h2{font-size:clamp(25px,3.4vw,34px);line-height:1.15;letter-spacing:-.022em;margin:0;max-width:22em;text-wrap:balance}section p{max-width:39em;margin:12px 0 0}
figure{margin:22px 0 0;overflow-x:auto}figure svg{width:100%;height:auto;min-width:600px;display:block}figcaption,.soft{color:#64736e;font-size:15px}figcaption{margin-top:6px;position:sticky;left:0}table{border-collapse:collapse;margin-top:20px;width:100%;font-variant-numeric:tabular-nums}th,td{text-align:right;padding:9px 0 9px 16px;border-bottom:1px solid #dfe6e3;white-space:nowrap}th:first-child,td:first-child{text-align:left;padding-left:0}th{font-weight:500;color:#64736e;font-size:15px}.scroll{overflow-x:auto}a{color:#00806a}footer{margin-top:64px;border-top:3px solid #00806a;padding-top:20px}"""


def page(snap=None, rows=None, done=None) -> str:
    if rows:
        lead = f"Six European banks with options in New York, one formula from 1973, and what the market asked on {snap.day.day} {snap.day:%B %Y}."; T = float(np.median([x["T"] for x in rows])); banks = {x["name"]: (x["S"], round(x["F"], 2), x["past"]) for x in rows}; body = market_part(rows, done) + model_part(banks, rows[0]["name"], snap.rate, T, "with the strike at today’s forward price", "$")
        data = f"<p>Quotes, share prices and the three-month US rate ({pct(snap.rate, 1)}): Yahoo Finance, updated every weekday. An option price here is the middle between bid and ask. Dividends are not guessed: the forward price comes from calls and puts with the same strike.</p>"
    else: lead = "Six European banks, one formula from 1973, and what it needs to know to be right."; body = model_part(OLD_BANKS, "UniCredit", OLD_RATE, OLD_T, "at the end of 2023 with the strike at the average of the quarter", "€"); data = "<p>The comparison with the market appears here after the first automatic update.</p>"
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>What an option price is made of</title><meta name="description" content="{lead}"><style>{CSS}</style></head><body><main><header><h1>Volatility is the part of an option price nobody can look up</h1><p>{lead}</p></header>{body}
<footer><p><strong>How it was made.</strong> <code>quotes.py</code> downloads the quotes, <code>pricing.py</code> holds the formulas, <code>market.py</code> the comparison, <code>build.py</code> writes this page and every sentence with a number. The tests check textbook prices, put-call parity, every sensitivity against a small move, and the volatilities on cases with a known answer.</p>{data}<p>Black-Scholes assumes European options and constant volatility. These options can be exercised early, so a small part of the gap comes from there.</p><p class="soft">A study, not investment advice. Personal project by <a href="https://edoardoterra.com">Edoardo Terra</a>. The views and code are my own and do not represent my current or past employers.</p></footer></main></body></html>"""


def main(offline=False):
    if offline: html = page()
    else:
        import market as M, quotes as Q
        try: snap = Q.fetch()
        except Q.Closed: print("The New York market is closed today. Nothing to update."); return
        rows = [x for x in (M.study(b, snap.day, snap.rate) for b in snap.banks) if x]
        if len(rows) < 4: raise SystemExit("Too few banks with clean quotes, nothing was written.")
        diary = M.record(HERE / "data" / "diary.csv", snap.day, rows); html = page(snap, rows, M.outcomes(diary, {b.ticker: b.closes for b in snap.banks}, snap.day))
    (HERE / "index.html").write_text(html, encoding="utf-8"); print("index.html written")


if __name__ == "__main__": main("--offline" in sys.argv)
