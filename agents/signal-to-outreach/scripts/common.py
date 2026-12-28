"""Shared settings and helpers for the signal-to-outreach demo. Standard library only."""
import csv
from datetime import date, timedelta
from pathlib import Path

MIN_SITES = 3          # below this the account is not in the segment
TIER_A_SITES = 6       # enough scale to be Tier A without a signal
SIGNAL_MAX_AGE = 90    # days; an older signal no longer says "now"
PROMOTING_RANK = 2     # only the two strongest signals lift an account to Tier A
WORD_LIMIT = 100       # email body, sign-off excluded

# Order in which signals get worked. Hiring first: it shows budget and pain for the same job.
SIGNAL_RANK = {"hiring": 1, "new_site": 2, "new_leader": 3, "acquisition": 4}


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return [{k: (v or "").strip() for k, v in row.items()} for row in csv.DictReader(f)]


def write_csv(path, rows, fields):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def next_business_day(d: date) -> date:
    d += timedelta(days=1)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d
