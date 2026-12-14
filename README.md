# BTC & USDT price logger

Logs **Bitcoin (BTC)** and **Tether (USDT)** USD prices into `data/prices.csv` every 4 hours via GitHub Actions, then commits the updated CSV back to this repository.

## CSV format

| Column | Description |
| --- | --- |
| `timestamp_utc` | ISO-8601 UTC time of the sample |
| `btc_usd` | BTC price in USD |
| `usdt_usd` | USDT price in USD |
| `source` | Price provider (`coingecko`) |

## How it runs

- Workflow: [`.github/workflows/fetch-prices.yml`](.github/workflows/fetch-prices.yml)
- Schedule: every 4 hours (`0 */4 * * *` UTC)
- Manual run: **Actions → Fetch BTC & USDT prices → Run workflow**

Prices come from the free [CoinGecko](https://www.coingecko.com/) simple price API (no API key required).

## Local usage

```bash
python3 fetch_prices.py
```

That appends one row to `data/prices.csv`.

## Requirements

- Python 3.10+ (stdlib only; no `pip install`)
- On GitHub: Actions enabled, and the default branch writable by `GITHUB_TOKEN` (default for public repos)
