"""Step 3. Check drafted emails before a person sees them.

  BLOCK   breaks a hard rule; it goes back to the prompt
  REVIEW  passes the rules but a person must read it (possible unsupported fact, Tier A,
          or part of the 1-in-10 sample)
  READY   passed, and not picked for review

Also applies the stop rule: once 20 emails have been reviewed, more than 1 factual error
in 20 pauses the sequence.

python scripts/check_emails.py --tiered sample-output/tiered_accounts.csv \
  --drafts sample-data/drafts.jsonl --reviews sample-data/reviews.csv --out sample-output
"""
import argparse
import json
import re
from pathlib import Path

from common import WORD_LIMIT, read_csv, write_csv

BANNED = ["guarantee", "revenue", "roi", "integrates with", "epic", "cerner"]
NUMBER_WORDS = {w: str(i) for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve".split())}
# Capitalized words that are always fine: the product, the sender, the template.
ALLOWED = {"acme", "scheduling", "daniel", "best", "hi", "i", "ai", "proof", "point"}
SIGN_OFF = re.compile(r"\n\s*Best,\s*\n\s*Daniel\s*$")
PROOF = re.compile(r"\[PROOF POINT: [^\]]+\]")
MIN_REVIEWED, MAX_ERROR_RATE = 20, 1 / 20


def words(text):
    return re.findall(r"[A-Za-z0-9][A-Za-z0-9'’-]*", text)


def hard_rules(text, row):
    body = SIGN_OFF.sub("", text)
    first_line = next((l for l in body.splitlines()[1:] if l.strip()), "")
    problems = []
    if row["signal_status"] != "live":
        problems.append("no live, sourced signal")
    if row["tier"] in ("C", "Out"):
        problems.append(f"tier {row['tier']} is not cleared for outreach")
    if len(words(body)) >= WORD_LIMIT:
        problems.append(f"{len(words(body))} words")
    if re.search(r"\d\s*%|\bpercent\b", text, re.I):
        problems.append("percentage")
    problems += [f"banned term: {t}" for t in BANNED if re.search(rf"\b{re.escape(t)}\b", text, re.I)]
    if re.search(r"\{[a-z_]+\}", text):
        problems.append("empty field")
    if not PROOF.search(text):
        problems.append("no proof point placeholder")
    if first_line.lower().startswith("i saw that"):
        problems.append('opens with "I saw that"')
    if not SIGN_OFF.search(text):
        problems.append("no sign-off")
    return problems


def unsupported(text, row):
    """Numbers and names in the email that were never passed to the prompt."""
    facts = " ".join(row[k] for k in
                     ("account", "signal", "sites", "other_context", "contact_name", "contact_title"))
    known = {w.lower() for w in words(facts)}
    known |= {NUMBER_WORDS[w] for w in known if w in NUMBER_WORDS} | ALLOWED
    body = PROOF.sub("", SIGN_OFF.sub("", text))
    found = []
    for sentence in re.split(r"(?<=[.?!])\s+|\n+", body):
        for i, w in enumerate(words(sentence)):
            base = re.sub(r"['’]s$", "", w).lower()
            is_number = base.isdigit() or (base in NUMBER_WORDS and base != "one")
            if is_number and NUMBER_WORDS.get(base, base) not in known:
                found.append(w)
            elif i > 0 and w[0].isupper() and base not in known:
                found.append(w)
    return found


def stop_rule(reviews):
    n = len(reviews)
    errors = sum(r["factual_error"].lower() == "yes" for r in reviews)
    if n < MIN_REVIEWED:
        return f"NOT ENOUGH DATA: {n} reviewed, need {MIN_REVIEWED}"
    verdict = "PAUSE" if errors / n > MAX_ERROR_RATE else "CONTINUE"
    return f"{verdict}: {errors} factual errors in {n} reviewed"


def check(drafts, accounts):
    results, passed = [], 0
    for d in drafts:
        row = accounts.get(d["account"])
        if row is None:
            results.append({"account": d["account"], "tier": "", "result": "BLOCK",
                            "reasons": "account not on the list"})
            continue
        problems = hard_rules(d["email"], row)
        if problems:
            result, reasons = "BLOCK", problems
        else:
            passed += 1
            reasons = [f"not in inputs: {w}" for w in unsupported(d["email"], row)]
            if row["tier"] == "A":
                reasons.append("Tier A")
            if passed % 10 == 1:
                reasons.append("1-in-10 sample")
            result = "REVIEW" if reasons else "READY"
        results.append({"account": d["account"], "tier": row["tier"], "result": result,
                        "reasons": "; ".join(reasons)})
    return results


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--tiered", required=True)
    p.add_argument("--drafts", required=True)
    p.add_argument("--reviews")
    p.add_argument("--out", default="sample-output")
    a = p.parse_args()

    accounts = {r["account"]: r for r in read_csv(a.tiered)}
    drafts = [json.loads(l) for l in Path(a.drafts).read_text(encoding="utf-8").splitlines() if l.strip()]
    results = check(drafts, accounts)
    write_csv(f"{a.out}/email_check.csv", results, ["account", "tier", "result", "reasons"])
    for r in results:
        print(f"{r['result']:<8}{r['account']:<28}{r['reasons']}")
    if a.reviews:
        print("\nStop rule:", stop_rule(read_csv(a.reviews)))


if __name__ == "__main__":
    main()
