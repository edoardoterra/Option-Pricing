# What an option price is made of

Live option quotes of six European banks against the Black-Scholes formula: Santander, BBVA, ING, Deutsche Bank, Barclays and UBS. What volatility does the market ask for, and how does it compare with what the shares have done?

**[Read the report →](https://edoardoterra.github.io/Option-Pricing/)**

## It updates itself

Every weekday, while New York is open, a workflow downloads the quotes, runs the tests, writes the report and publishes it. If the market is closed nothing changes. If something fails, the last good report stays online and an issue opens here.

Each run adds a line per bank to `data/diary.csv`: implied volatility, past volatility, slope, typical miss. When the options expire, the report compares what the market feared with what happened.

| File | Content |
|---|---|
| `quotes.py` | Downloads quotes, share prices and the short rate from Yahoo Finance |
| `pricing.py` | The formulas: prices, Greeks, implied volatility, local volatility |
| `market.py` | Cleans the quotes, finds the forward price, measures the gap, keeps the diary |
| `build.py` | Writes the report, numbers and sentences |
| `tests/` | Textbook prices, put-call parity, sensitivities, volatilities on cases with a known answer, the download |

```
pip install -r requirements.txt
python build.py
python -m pytest
```

## What changed from the first version

- **Data** came from a Bloomberg workbook of 2023 that nobody else could open. Now they are online and always current. The banks changed with them: these six have options in New York with free quotes, which Intesa Sanpaolo, UniCredit, BNP Paribas and Crédit Agricole do not.
- **Implied volatility** was worked out from the model's own prices, and Newton's method ran away on some strikes. It now takes market prices, uses a method that cannot diverge, and returns nothing when a price is impossible.
- **Local volatility** left out the interest-rate term, and showed 44% to 48% where the answer was 41.6%.
- **The gap** between model and market was shown but never measured. Now it is.

## Limits

Black-Scholes assumes European options and constant volatility. These options can be exercised early. Quotes come from an unofficial, free source and can be late or wrong: wide, one-sided and crossed quotes are left out.

## Disclaimer

This is a personal project. The views, code, and opinions expressed here are my own and do not represent those of my current or past employers. It is not investment advice.

Made by **Edoardo Terra** · [edoardoterra.com](https://edoardoterra.com) · [LinkedIn](https://www.linkedin.com/in/edoardo-t-893473178)
