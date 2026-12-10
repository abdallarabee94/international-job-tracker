import sys, unittest
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import schedule_gate as G

U = lambda *a: datetime(*a, tzinfo=timezone.utc)


class Gate(unittest.TestCase):
    # December: Cairo is UTC+2, so 08:00 Cairo = 06:00 UTC.
    def test_first_trigger_after_eight_runs(self):
        self.assertTrue(G.should_run("schedule", U(2026, 12, 11, 6, 9), U(2026, 12, 10, 6, 9))[0])

    def test_backup_trigger_skips_after_scan(self):
        self.assertFalse(G.should_run("schedule", U(2026, 12, 11, 6, 40), U(2026, 12, 11, 6, 12))[0])

    def test_trigger_before_eight_skips_when_yesterday_scanned(self):
        # A 05:07 UTC slot in winter is 07:07 Cairo: yesterday's window, already scanned.
        self.assertFalse(G.should_run("schedule", U(2026, 12, 11, 5, 7), U(2026, 12, 10, 6, 9))[0])

    def test_late_trigger_after_midnight_does_not_steal_next_scan(self):
        # The 10 Dec 06:00 UTC trigger fired at 22:20 UTC (00:20 Cairo on 11 Dec), after the 10 Dec scan.
        self.assertFalse(G.should_run("schedule", U(2026, 12, 10, 22, 20), U(2026, 12, 10, 6, 9))[0])
        # It must not block the 08:00 scan on 11 Dec.
        self.assertTrue(G.should_run("schedule", U(2026, 12, 11, 6, 7), U(2026, 12, 10, 6, 9))[0])

    def test_late_trigger_catches_up_a_missed_day(self):
        self.assertTrue(G.should_run("schedule", U(2026, 12, 10, 22, 20), U(2026, 12, 9, 21, 24))[0])

    def test_summer_time(self):
        # July: Cairo is UTC+3, so 08:00 Cairo = 05:00 UTC.
        self.assertTrue(G.should_run("schedule", U(2026, 7, 1, 5, 7), U(2026, 6, 30, 5, 9))[0])
        self.assertFalse(G.should_run("schedule", U(2026, 7, 1, 4, 37), U(2026, 6, 30, 5, 9))[0])

    def test_manual_always_runs(self):
        self.assertTrue(G.should_run("workflow_dispatch", U(2026, 12, 11, 6, 40), U(2026, 12, 11, 6, 12))[0])

    def test_missing_summary_runs(self):
        self.assertTrue(G.should_run("schedule", U(2026, 12, 11, 6, 7), None)[0])
        self.assertIsNone(G.last_scan("/nonexistent/summary.json"))


class HtmlCleanup(unittest.TestCase):
    def test_greenhouse_escaped_salary(self):
        import qualify as Q
        raw = 'Salary Range&lt;/div&gt;&lt;div class=&quot;pay-range&quot;&gt;&lt;span&gt;$95,200&lt;/span&gt;&lt;span class=&quot;divider&quot;&gt;&amp;mdash;&lt;/span&gt;&lt;span&gt;$160,800 USD&lt;/span&gt;'
        text = Q.plain(raw)
        self.assertEqual(text, "Salary Range $95,200 — $160,800 USD")
        sal = Q.normalize_salary(text, default_period="yearly")
        self.assertEqual(sal["min"], round(95200 / 12, 2))

    def test_ats_description_salary(self):
        import fetch_ats_jobs as F
        content = '&lt;p&gt;Great team.&lt;/p&gt;&lt;div class=&quot;title&quot;&gt;Salary Range&lt;/div&gt;&lt;div class=&quot;pay-range&quot;&gt;&lt;span&gt;$60,000&lt;/span&gt;&lt;span&gt;&amp;mdash;&lt;/span&gt;&lt;span&gt;$70,000 USD&lt;/span&gt;&lt;/div&gt;'
        snippet = F.salary_from_description(content)
        self.assertNotIn("&lt;", snippet)
        self.assertIn("$60,000", snippet)


if __name__ == "__main__":
    unittest.main()
