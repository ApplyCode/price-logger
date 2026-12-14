#!/usr/bin/env python3
"""Fetch BTC and USDT USD prices and append them to a CSV file."""

from __future__ import annotations

import argparse
import csv
import json
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

COINGECKO_URL = (
    "https://api.coingecko.com/api/v3/simple/price"
    "?ids=bitcoin,tether&vs_currencies=usd"
)
CSV_PATH = Path(__file__).resolve().parent / "data" / "prices.csv"
FIELDNAMES = ("timestamp_utc", "btc_usd", "usdt_usd", "source")
USER_AGENT = "btc-usdt-price-logger/1.0"


def fetch_prices() -> tuple[float, float]:
    request = urllib.request.Request(
        COINGECKO_URL,
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"CoinGecko HTTP {exc.code}: {body}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"CoinGecko request failed: {exc.reason}") from exc

    try:
        btc_usd = float(payload["bitcoin"]["usd"])
        usdt_usd = float(payload["tether"]["usd"])
    except (KeyError, TypeError, ValueError) as exc:
        raise RuntimeError(f"Unexpected CoinGecko payload: {payload}") from exc

    return btc_usd, usdt_usd


def last_sample_time() -> datetime | None:
    if not CSV_PATH.exists() or CSV_PATH.stat().st_size == 0:
        return None

    last_row: dict[str, str] | None = None
    with CSV_PATH.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            last_row = row

    if not last_row or not last_row.get("timestamp_utc"):
        return None

    raw = last_row["timestamp_utc"].strip()
    try:
        return datetime.strptime(raw, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError as exc:
        raise RuntimeError(f"Invalid timestamp in CSV: {raw}") from exc


def should_skip(min_interval_hours: float | None) -> str | None:
    if min_interval_hours is None or min_interval_hours <= 0:
        return None

    previous = last_sample_time()
    if previous is None:
        return None

    age = datetime.now(timezone.utc) - previous
    minimum = timedelta(hours=min_interval_hours)
    if age < minimum:
        remaining = minimum - age
        hours = remaining.total_seconds() / 3600
        return (
            f"Skipping fetch; last sample was {previous.strftime('%Y-%m-%dT%H:%M:%SZ')} "
            f"({age.total_seconds() / 3600:.2f}h ago). "
            f"Need {min_interval_hours:g}h gap ({hours:.2f}h left)."
        )
    return None


def append_row(btc_usd: float, usdt_usd: float) -> dict[str, str]:
    CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    write_header = not CSV_PATH.exists() or CSV_PATH.stat().st_size == 0
    row = {
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "btc_usd": f"{btc_usd:.8f}".rstrip("0").rstrip("."),
        "usdt_usd": f"{usdt_usd:.8f}".rstrip("0").rstrip("."),
        "source": "coingecko",
    }

    with CSV_PATH.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES)
        if write_header:
            writer.writeheader()
        writer.writerow(row)

    return row


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--min-interval-hours",
        type=float,
        default=None,
        help=(
            "Skip fetching when the newest CSV row is newer than this many hours. "
            "Used by the scheduled GitHub Action so hourly cron attempts still "
            "produce roughly one sample every 4 hours."
        ),
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        skip_reason = should_skip(args.min_interval_hours)
        if skip_reason:
            print(skip_reason)
            return 0

        btc_usd, usdt_usd = fetch_prices()
        row = append_row(btc_usd, usdt_usd)
    except Exception as exc:  # noqa: BLE001 - surface failures to Actions logs
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(
        f"Logged {row['timestamp_utc']}: "
        f"BTC=${row['btc_usd']} USDT=${row['usdt_usd']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
