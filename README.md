# Option Pricing in Leading European Banks

**How close does Black-Scholes get to the market?**
This project prices options on six of Europe's largest banks, measures their risk sensitivities, rebuilds their volatility from market prices and then puts the theory side by side with real market valuations (2023 data).

**[Open the pricing report →](https://edoardoterra.github.io/Option-Pricing/Pricing%20Analysis%20of%20Options%20in%20Leading%20European%20Banks.html)**
&nbsp;&nbsp;·&nbsp;&nbsp;
**[Open the theory vs market report →](https://edoardoterra.github.io/Option-Pricing/Comparison%20between%20theoretical%20pricing%20of%20options%20and%20real%20markets%20valuation%20.html)**

**Banks covered:** Intesa Sanpaolo · UniCredit · Santander · BBVA · Crédit Agricole · BNP Paribas

## What's inside

| Step | Method |
|---|---|
| **Pricing** | Black-Scholes closed-form prices for European calls and puts |
| **Risk** | The Greeks: Delta, Gamma, Vega, Theta and Rho |
| **Implied volatility** | Newton-Raphson inversion of Black-Scholes, using Vega as the derivative |
| **Local volatility** | A volatility surface built with finite differences, interpolated with SciPy and plotted in 3D |
| **Reality check** | Market call prices and at-the-money strikes over time, compared with the theoretical values |

## The model

$$C = S_0\,N(d_1) - K e^{-rT} N(d_2) \qquad\qquad P = K e^{-rT} N(-d_2) - S_0\,N(-d_1)$$

$$d_1 = \frac{\ln(S_0/K) + \left(r + \frac{1}{2}\sigma^2\right)T}{\sigma\sqrt{T}} \qquad\qquad d_2 = d_1 - \sigma\sqrt{T}$$

## Files

| File | Content |
|---|---|
| `Pricing Analysis of Options in Leading European Banks.html` | Pricing, Greeks, implied and local volatility |
| `Comparison between theoretical pricing of options and real markets valuation .html` | Theoretical against market prices for the six banks |

Both files are exported Jupyter notebooks, with code, charts and results on a single page. Use the report links above to read them in the browser.

## Built with

Python · pandas · NumPy · SciPy · matplotlib · Jupyter

## Disclaimer

This is a personal project. The views, code, and opinions expressed here are my own and do not represent those of my current or past employers.

---

Made by **Edoardo Terra** · [edoardoterra.com](https://edoardoterra.com) · [LinkedIn](https://www.linkedin.com/in/edoardo-t-893473178) · [More projects](https://github.com/edoardoterra)
