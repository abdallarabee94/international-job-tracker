import sys, unittest
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fetch_jobs as F

NOW = datetime.now(timezone.utc)


def wwr_item(title, region, age_days=1):
    date = format_datetime(NOW - timedelta(days=age_days))
    return f"<item><title>{title}</title><region>{region}</region><category>Customer Support</category><type>Full-Time</type><description>Help customers</description><pubDate>{date}</pubDate><link>https://weworkremotely.com/remote-jobs/x-{len(title)}</link></item>"


class WeWorkRemotely(unittest.TestCase):
    def parse(self, *items):
        return [F.enrich(j) for j in F.parse_wwr("<rss><channel>" + "".join(items) + "</channel></rss>")]

    def test_company_region_and_field(self):
        job, = self.parse(wwr_item("Acme: Customer Support Agent", "Anywhere in the World"))
        self.assertEqual((job["company"], job["title"], job["eligibility"], job["field"]), ("Acme", "Customer Support Agent", "Worldwide", "customer_support"))

    def test_region_limit_old_and_unrelated(self):
        jobs = self.parse(wwr_item("Acme: Customer Support Agent", "USA Only"), wwr_item("Acme: Help Desk Technician", "Anywhere in the World", 90), wwr_item("Acme: Sales Director", "Anywhere in the World"))
        self.assertEqual([j["eligibility"] for j in jobs], ["Not eligible"])


class Himalayas(unittest.TestCase):
    base = {"title": "Cloud Support Engineer", "companyName": "Acme", "guid": "https://himalayas.app/companies/acme/jobs/cloud", "applicationLink": "https://himalayas.app/companies/acme/jobs/cloud",
            "description": "<p>Support</p>", "locationRestrictions": [], "minSalary": 12, "maxSalary": 15, "currency": "USD", "salaryPeriod": "hourly", "pubDate": NOW.timestamp()}

    def one(self, **changes):
        job, = F.parse_himalayas([dict(self.base, **changes)])
        return F.enrich(job)

    def test_worldwide_hourly(self):
        job = self.one()
        self.assertEqual((job["eligibility"], job["field"]), ("Worldwide", "cloud_support"))
        self.assertAlmostEqual(job["salary_monthly_usd"], 2080, places=0)
        self.assertTrue(job["qualification"]["qualified"])

    def test_egypt_in_long_country_list(self):
        countries = ["Albania", "Algeria", "Egypt", "France", "Kenya", "Spain", "Turkey"]
        self.assertEqual(self.one(locationRestrictions=countries)["eligibility"], "Egypt accepted")
        self.assertEqual(self.one(locationRestrictions=["Germany"])["eligibility"], "Not eligible")

    def test_salary_is_not_guessed(self):
        self.assertIsNone(self.one(currency="EUR")["salary_monthly_usd"])
        self.assertIsNone(self.one(salaryPeriod="fortnightly")["salary_monthly_usd"])

    def test_milliseconds(self):
        self.assertEqual(self.one(pubDate=NOW.timestamp() * 1000)["published_at"][:10], NOW.date().isoformat())


class Matches(unittest.TestCase):
    def test_short_list_rules(self):
        def job(title, **kw):
            return F.enrich({"id": title, "title": title, "company": "A", "url": "https://a.example/" + title, "source": "Manual", "work": "Fully remote", "eligibility": "Worldwide", "salary_monthly_usd": 1500, **kw})
        jobs = [job("Customer Support Agent"), job("Customer Support Agent (German)"), job("IT Support Specialist", eligibility="Not eligible"), job("KYC Analyst"), job("Help Desk Agent", salary_monthly_usd=300)]
        out = F.matches_payload(jobs, NOW)
        self.assertEqual([j["title"] for j in out["jobs"]], ["Customer Support Agent"])
        self.assertEqual(out["by_field"]["customer_support"], 1)


if __name__ == "__main__":
    unittest.main()
