"""Step 2. Fill the email prompt for every account that has a live, sourced signal.

Accounts without one are written as SKIP, so nothing gets a generic email.

python scripts/build_prompts.py --tiered sample-output/tiered_accounts.csv --out sample-output
"""
import argparse
import json
from pathlib import Path

from common import read_csv

PROMPT_FILE = Path(__file__).resolve().parent.parent / "references" / "email_prompt_v2.txt"


def ready(row):
    return row["action"] in ("Create high-priority HubSpot task", "Add to weekly batch")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--tiered", required=True)
    p.add_argument("--out", default="sample-output")
    a = p.parse_args()

    template = PROMPT_FILE.read_text(encoding="utf-8")
    Path(a.out).mkdir(parents=True, exist_ok=True)
    written = skipped = 0
    with open(f"{a.out}/prompts.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for r in read_csv(a.tiered):
            if ready(r):
                prompt = template.format(
                    first_name=r["contact_name"].split()[0], title=r["contact_title"],
                    account=r["account"], signal=r["signal"], signal_source=r["signal_source"],
                    sites=r["sites"], other_context=r["other_context"] or "(none)")
                written += 1
            else:
                prompt = "SKIP"
                skipped += 1
            f.write(json.dumps({"account": r["account"], "prompt": prompt}) + "\n")
    print(f"{written} prompts written, {skipped} skipped")


if __name__ == "__main__":
    main()
