# Signal to Outreach

A Claude skill that turns a list of target accounts into outreach worth sending: it tiers accounts on evidence, drafts an email only when there is a dated reason to write, and checks every draft before a person sees it.

**Status:** prototype. The method comes from a real 17-account build in Clay and HubSpot. This folder is a runnable version on synthetic data. It is not in daily production like the other agents in this repo.

## Problem

AI makes it cheap to write a thousand outbound emails, and most of them say nothing true or timely. Two things go wrong: the account data is guessed, and the model adds a fact nobody gave it. Both reach the prospect under a rep's name.

## How it works

1. **Tier on evidence** (`tier_accounts.py`). When two pages disagree on size, the lower count wins. An unconfirmed count can never be Tier A, however good the signal looks.
2. **Write only with a reason** (`build_prompts.py`). Each prompt carries only sourced facts. No live signal means `SKIP`, not a generic email.
3. **Check every draft** (`check_emails.py`). Hard rules block it, unsupported names and numbers send it to a person, and a stop rule pauses the sequence if errors climb.

```
Clay research columns -> tiered accounts -> prompt or SKIP -> Claude draft
                                                                 |
        HubSpot task or weekly batch <- person reviews <- BLOCK / REVIEW / READY
```

These scripts cover the middle of that flow. Clay, the Claude call and the HubSpot write are not included.

## Guardrails

- **No signal, no email.** A signal needs a type, a date in the last 90 days and a source link.
- **Facts are passed in or not used.** Names and numbers missing from the inputs are flagged.
- **Tier A is always read by a person,** plus 1 in 10 of the rest.
- **Stop rule:** more than 1 factual error in 20 reviewed emails pauses the sequence.
- **Nothing sends itself.**

## Result

From the real build (17 accounts, segment and names withheld):

- Hand-checked 10 accounts against their source pages: **8 held, 2 did not.** One was moved down a tier until its count could be confirmed.
- Ran the same site check in Clay on all 17: it matched my count on 10, differed on 3 and found no count on 4.
- The Clay hiring search found two open roles I had missed, and both accounts moved up a tier.
- A HubSpot workflow assigned the owner, created the task and set the lead status for accounts with a dated signal.

**Not built:** a live Clay to HubSpot sync (I moved results by import), scheduled re-runs, and three of the four signal columns. No emails were sent, so there are no reply rates to report.

## Run the demo

Standard library only, Python 3.9+.

```bash
python scripts/tier_accounts.py --accounts sample-data/accounts.csv --as-of 2026-12-28 --out sample-output
python scripts/build_prompts.py --tiered sample-output/tiered_accounts.csv --out sample-output
python scripts/check_emails.py --tiered sample-output/tiered_accounts.csv \
  --drafts sample-data/drafts.jsonl --reviews sample-data/reviews.csv --out sample-output
python -m unittest discover -s tests
```

The sample drafts include planted mistakes (an invented city, a percentage, a missing sign-off, an email with no signal) so you can see each check fire. A pre-built run is in `sample-output/`.

## Known limits

- The fact check covers names and numbers only. It will not catch a false claim written in plain lowercase words, which is why people still review.
- Tier thresholds and signal order are judgment calls. They should be reset once there are real reply rates.

## Data note

All accounts, people, domains and emails here are synthetic, and "Acme Scheduling" is a made-up product.
