"""Step 1. Tier accounts on evidence and decide what happens to each one.

python scripts/tier_accounts.py --accounts sample-data/accounts.csv --as-of 2026-12-28 --out sample-output
"""
import argparse
from datetime import date

from common import (MIN_SITES, PROMOTING_RANK, SIGNAL_MAX_AGE, SIGNAL_RANK, TIER_A_SITES,
                    next_business_day, read_csv, write_csv)

FIELDS = ["account", "domain", "state", "sites", "count_confirmed", "tier", "tier_reason",
          "signal_type", "signal", "signal_date", "signal_source", "signal_status",
          "action", "task_due", "contact_name", "contact_title", "other_context"]


def site_count(row):
    """When two public pages disagree, the lower count wins."""
    counts = [int(row[c]) for c in ("sites_primary", "sites_secondary") if row[c]]
    return min(counts) if counts else 0


def signal_status(row, as_of):
    if not row["signal"]:
        return "none"
    if not row["signal_source"]:
        return "no source"
    if row["signal_type"] not in SIGNAL_RANK:
        return "unknown type"
    if not row["signal_date"]:
        return "undated"
    age = (as_of - date.fromisoformat(row["signal_date"])).days
    if age < 0:
        return "future date"
    return "live" if age <= SIGNAL_MAX_AGE else "stale"


def tier(row, as_of):
    sites = site_count(row)
    status = signal_status(row, as_of)
    confirmed = row["count_confirmed"].lower() == "yes"

    if sites < MIN_SITES:
        t, why = "Out", f"{sites} sites on the lower count; segment needs {MIN_SITES}"
    elif not confirmed:
        # A live signal never promotes an account whose site count is unproven.
        t, why = "C", "site count not confirmed on a public page"
    elif sites >= TIER_A_SITES:
        t, why = "A", f"{sites} confirmed sites"
    elif status == "live" and SIGNAL_RANK[row["signal_type"]] <= PROMOTING_RANK:
        t, why = "A", f"{sites} confirmed sites and a live {row['signal_type']} signal"
    else:
        t, why = "B", f"{sites} confirmed sites, no top-ranked live signal"

    due = ""
    if t == "Out":
        action = "Leave off the list"
    elif t == "C":
        action = "Confirm site count before any outreach"
    elif status == "no source":
        action = "Find the source link before any outreach"
    elif status == "live" and t == "B":
        action = "Add to weekly batch"
    elif status == "live":
        action = "Create high-priority HubSpot task"
        due = next_business_day(as_of).isoformat()
    else:
        action = "Hold until a signal appears"

    return {**row, "sites": sites, "tier": t, "tier_reason": why,
            "signal_status": status, "action": action, "task_due": due}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--accounts", required=True)
    p.add_argument("--as-of", default=date.today().isoformat())
    p.add_argument("--out", default="sample-output")
    a = p.parse_args()
    as_of = date.fromisoformat(a.as_of)

    rows = [tier(r, as_of) for r in read_csv(a.accounts)]
    rows.sort(key=lambda r: ("ABC".find(r["tier"]) if r["tier"] != "Out" else 9,
                             r["signal_status"] != "live",
                             SIGNAL_RANK.get(r["signal_type"], 9), r["account"]))
    write_csv(f"{a.out}/tiered_accounts.csv", rows, FIELDS)
    for r in rows:
        print(f"{r['tier']:<4}{r['account']:<28}{r['signal_status']:<11}{r['action']}")


if __name__ == "__main__":
    main()
