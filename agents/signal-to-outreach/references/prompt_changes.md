# What changed between prompt v1 and v2

Each fix came from reading real outputs, then changing the prompt instead of hand-editing the email.

| Problem in v1 output | Fix in v2 |
|---|---|
| An email used a fact that was not in its inputs | Added an `other_context` field. A fact is either passed in or not used |
| Two of three emails opened with "I saw that" | "Vary the opening; do not start with 'I saw that'" |
| No sign-off | "Sign off with 'Best,' then 'Daniel'" |

The checker (`scripts/check_emails.py`) tests for all three, so an old problem cannot quietly return.
