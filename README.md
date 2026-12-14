# BTC & USDT price logger

Logs **Bitcoin (BTC)** and **Tether (USDT)** USD prices into `data/prices.csv` every ~4 hours via GitHub Actions, then commits the updated CSV back to this repository.

## CSV format

| Column | Description |
| --- | --- |
| `timestamp_utc` | ISO-8601 UTC time of the sample |
| `btc_usd` | BTC price in USD |
| `usdt_usd` | USDT price in USD |
| `source` | Price provider (`coingecko`) |

## How it runs

- Workflow: [`.github/workflows/fetch-prices.yml`](.github/workflows/fetch-prices.yml)
- Schedule: hourly at `:23` UTC (`23 * * * *`)
- Spacing: scheduled runs call `fetch_prices.py --min-interval-hours 3.75`, so a new CSV row is written about every 4 hours even when GitHub skips some cron ticks
- Manual run: **Actions → Fetch BTC and USDT prices → Run workflow** (always writes a row)

GitHub’s own cron is best-effort and often delayed or skipped, especially on the hour. The hourly-with-gate approach is more reliable than a single `*/4` schedule.

Prices come from the free [CoinGecko](https://www.coingecko.com/) simple price API (no API key required).

## If scheduled runs never appear

Symptoms: workflow stays **active**, manual **Run workflow** still works, but Actions shows **zero** runs with event `schedule`.

Cause: GitHub ties each schedule to the user who last changed the `cron:` line. When that actor is a bot (for example `cursor[bot]`) or later loses access, schedule events can fail silently.

Fix (takes about a minute):

1. Open [`.github/workflows/fetch-prices.yml`](.github/workflows/fetch-prices.yml) on `main` while signed in as a human with write access (not a bot).
2. Change the cron minute by one (for example `23` → `24`) and **Commit changes** directly to `main`.
3. Optionally run **Actions → Fetch BTC and USDT prices → Run workflow** once to fill any gap.
4. Wait for the next `:MM` UTC tick and confirm a run with event `schedule` appears.

Pushing a cron edit as a bot does **not** repair this; the commit that changes `cron:` must come from a human GitHub user.

## Local usage

```bash
python3 fetch_prices.py
# or, to mimic the scheduled gate:
python3 fetch_prices.py --min-interval-hours 3.75
```

That appends one row to `data/prices.csv` (unless the min-interval gate skips).

## Requirements

- Python 3.10+ (stdlib only; no `pip install`)
- On GitHub: Actions enabled, and the default branch writable by `GITHUB_TOKEN` (default for public repos)
