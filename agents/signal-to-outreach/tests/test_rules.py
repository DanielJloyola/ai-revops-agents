"""python -m unittest discover -s tests"""
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from check_emails import hard_rules, stop_rule, unsupported  # noqa: E402
from common import next_business_day  # noqa: E402
from tier_accounts import tier  # noqa: E402

AS_OF = date(2026, 12, 28)


def account(**kw):
    base = dict(account="Test Clinics", sites_primary="4", sites_secondary="4", count_confirmed="yes",
                contact_name="Ana Ruiz", contact_title="COO", signal_type="hiring",
                signal="Test posted for a Scheduler", signal_date="2026-12-10",
                signal_source="https://test.example", other_context="")
    return {**base, **kw}


EMAIL = ("Hi Ana,\n\nTest posted for a Scheduler.\n\nAcme Scheduling books visits.\n\n"
         "[PROOF POINT: group, measure]\n\nWho books today?\n\nBest,\nDaniel")


def row(**kw):
    r = tier(account(**kw), AS_OF)
    return {**r, "sites": str(r["sites"])}


class Tiering(unittest.TestCase):
    def test_lower_count_wins(self):
        self.assertEqual(row(sites_primary="2", sites_secondary="5")["tier"], "Out")

    def test_live_signal_makes_tier_a(self):
        self.assertEqual(row()["tier"], "A")

    def test_weaker_signal_goes_to_weekly_batch(self):
        r = row(signal_type="acquisition")
        self.assertEqual((r["tier"], r["action"]), ("B", "Add to weekly batch"))

    def test_signal_cannot_promote_unconfirmed_count(self):
        r = row(count_confirmed="no")
        self.assertEqual((r["tier"], r["task_due"]), ("C", ""))

    def test_stale_signal_is_ignored(self):
        self.assertEqual(row(signal_date="2026-08-01")["tier"], "B")

    def test_large_account_without_source_gets_no_task(self):
        r = row(sites_primary="8", sites_secondary="8", signal_source="")
        self.assertEqual((r["tier"], r["task_due"]), ("A", ""))

    def test_friday_rolls_to_monday(self):
        self.assertEqual(next_business_day(date(2027, 1, 8)), date(2027, 1, 11))


class EmailRules(unittest.TestCase):
    def test_clean_email_passes(self):
        self.assertEqual(hard_rules(EMAIL, row()), [])
        self.assertEqual(unsupported(EMAIL, row()), [])

    def test_percentage_blocked(self):
        self.assertIn("percentage", hard_rules(EMAIL.replace("visits", "visits 30% faster"), row()))

    def test_no_signal_blocked(self):
        self.assertIn("no live, sourced signal", hard_rules(EMAIL, row(signal="")))

    def test_length_blocked(self):
        self.assertTrue(any("words" in p for p in hard_rules(EMAIL.replace("visits", "visits " * 100), row())))

    def test_invented_place_and_number_flagged(self):
        bad = EMAIL.replace("books visits", "books visits in Denver for nine sites")
        self.assertEqual(unsupported(bad, row()), ["Denver", "nine"])

    def test_spelled_number_matches_digit(self):
        self.assertEqual(unsupported(EMAIL.replace("books visits", "books visits at four clinics"), row()), [])


class StopRule(unittest.TestCase):
    def test_boundaries(self):
        ok, bad = {"factual_error": "no"}, {"factual_error": "yes"}
        self.assertTrue(stop_rule([ok] * 5).startswith("NOT ENOUGH"))
        self.assertTrue(stop_rule([ok] * 19 + [bad]).startswith("CONTINUE"))
        self.assertTrue(stop_rule([ok] * 18 + [bad] * 2).startswith("PAUSE"))


if __name__ == "__main__":
    unittest.main()
