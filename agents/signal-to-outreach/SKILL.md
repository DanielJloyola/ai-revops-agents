---
name: signal-to-outreach
description: Turn a target account list into checked outbound email drafts. Tiers accounts on confirmed evidence, drafts only for accounts with a live, sourced buying signal, and checks every draft for unsupported facts and banned claims. Use when asked to tier accounts, find who to contact now, write outbound from buying signals, or QA a batch of AI-written emails.
---

# Signal to Outreach

> Portfolio version by Daniel Loyola. The product, accounts and people are synthetic.

The deliverable is a tiered account list and a set of drafts marked BLOCK, REVIEW or READY.
**Never send an email or enroll a contact.** A person does that.

## Input

A CSV with the columns in `sample-data/accounts.csv`. Every signal needs a type, date and source link.
If a value is unknown, leave it blank. Do not fill a gap with a guess.

## Steps

1. **Tier the accounts.**
   ```bash
   python scripts/tier_accounts.py --accounts <accounts.csv> --as-of <YYYY-MM-DD> --out <folder>
   ```
2. **Build the prompts.**
   ```bash
   python scripts/build_prompts.py --tiered <folder>/tiered_accounts.csv --out <folder>
   ```
3. **Draft.** Answer each prompt in `prompts.jsonl` exactly as written. Leave out every `SKIP`.
   Save one JSON object per line to `drafts.jsonl`: `{"account": "...", "email": "..."}`.
4. **Check the drafts.**
   ```bash
   python scripts/check_emails.py --tiered <folder>/tiered_accounts.csv --drafts drafts.jsonl --out <folder>
   ```
5. **Report** the tier counts, what was skipped and why, and every BLOCK and REVIEW with its reason.

## Rules

| Tier | Meaning | Action |
|---|---|---|
| A | 6+ confirmed sites, or 3+ with a live hiring or new-site signal | Task due in one business day if the signal is live; otherwise hold |
| B | 3 to 5 confirmed sites without one of those signals | Weekly batch if another signal is live; otherwise hold |
| C | 3+ sites, count not confirmed | Confirm first. No outreach |
| Out | Under 3 sites on the lower count | Leave off |

- Two sources disagree: use the lower count.
- A draft is blocked: fix the prompt or the data and redraft. Do not hand-edit it past the check, and do not loosen a rule to let it through.
- "Not in inputs" means the draft used a name or number it was not given. Remove it, or add it to the account data with a source.
- The stop rule says PAUSE: stop drafting and tell the user.

## References

- `references/signals.md`: the four signals, their order and how to detect each
- `references/email_prompt_v2.txt`: the live prompt
- `references/prompt_changes.md`: what version 1 got wrong
