import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import qualify as Q


class Eligibility(unittest.TestCase):
    def check(self, loc, desc, expected):
        self.assertEqual(Q.classify_eligibility(loc, desc)[0], expected, (loc, desc))

    def test_country_list_is_not_worldwide(self):
        self.check("Argentina, Brazil, Mexico", "We hire anywhere in the world", "Not eligible")

    def test_employer_override_of_ats_country_list(self):
        self.check("Poland, Serbia, Spain", "We welcome applicants from anywhere in the world—please disregard the listed countries, which are included only due to system requirements.", "Worldwide")
        self.check("Poland, Serbia, Spain", "Please disregard the listed countries. Candidates must be based in the EU.", "Not eligible")

    def test_us_only(self):
        self.check("US Only", "", "Not eligible")
        self.check("New York, NY or Remote", "", "Not eligible")

    def test_us_only_in_title(self):
        self.assertEqual(Q.classify_eligibility("Worldwide", "", "Customer Support Representative (US-REMOTE)")[0], "Not eligible")
        self.assertEqual(Q.classify_eligibility("Worldwide", "", "Help us support users")[0], "Worldwide")

    def test_worldwide(self):
        self.check("Worldwide", "Great team", "Worldwide")
        self.check("Anywhere", "", "Worldwide")

    def test_worldwide_but_restricted_in_text(self):
        self.check("Worldwide", "Candidates must be based in the United States.", "Not eligible")

    def test_egypt(self):
        self.check("Egypt", "", "Egypt accepted")
        self.check("Remote", "We are hiring in Egypt and Jordan.", "Egypt accepted")
        self.check("Worldwide", "Excluding Egypt due to payroll.", "Not eligible")

    def test_region_may_include_egypt(self):
        self.check("EMEA", "", "Unverified")

    def test_remote_alone_is_unverified(self):
        self.check("Remote", "", "Unverified")
        self.check("Remote — location not specified", "", "Unverified")


class Salary(unittest.TestCase):
    def test_periods(self):
        self.assertEqual(Q.normalize_salary("$ 72000 - $ 84000 yearly")["min"], 6000)
        self.assertEqual(Q.normalize_salary("US$1,200–1,600 per month")["max"], 1600)
        self.assertAlmostEqual(Q.normalize_salary("$10/hour")["min"], 1733.33, places=2)

    def test_no_guessing(self):
        self.assertIsNone(Q.normalize_salary(""))
        self.assertIsNone(Q.normalize_salary("€50k per year"))
        self.assertIsNone(Q.normalize_salary("$4000"))  # no period, not annual-sized

    def test_annual_default_only_for_large_numbers(self):
        self.assertEqual(Q.normalize_salary("$60k - $80k", "yearly")["min"], 5000)


class Qualification(unittest.TestCase):
    base = {"work": "Fully remote", "eligibility": "Worldwide", "salary_monthly_usd": 1200}

    def test_all_three(self):
        self.assertTrue(Q.qualify(self.base)["qualified"])

    def test_each_rule(self):
        self.assertFalse(Q.qualify(dict(self.base, eligibility="Unverified"))["qualified"])
        self.assertFalse(Q.qualify(dict(self.base, salary_monthly_usd=None))["qualified"])
        self.assertFalse(Q.qualify(dict(self.base, salary_monthly_usd=500))["qualified"])
        self.assertFalse(Q.qualify(dict(self.base, work="Hybrid"))["qualified"])


class Matching(unittest.TestCase):
    def test_support_fintech_scores_high(self):
        m = Q.match_job({"title": "Customer Support Specialist (Crypto)", "description_excerpt": "KYC, deposits and withdrawals, Zendesk, live chat", "eligibility": "Worldwide", "salary_monthly_usd": 1500})
        self.assertEqual(m["decision"], "Strong Match")

    def test_keyword_in_other_job_family_capped(self):
        job = {"title": "Senior Product Manager – Universal KYC", "description_excerpt": "fintech payments kyc onboarding",
               "eligibility": "Worldwide", "salary_monthly_usd": 10000}
        self.assertLess(Q.match_job(job)["score"], 45)

    def test_unrelated_role_capped(self):
        m = Q.match_job({"title": "Senior Backend Developer", "description_excerpt": "fintech payments python", "eligibility": "Worldwide", "salary_monthly_usd": 9000})
        self.assertEqual(m["decision"], "Weak Match")


class Fields(unittest.TestCase):
    def check(self, expected, *titles):
        for title in titles:
            self.assertEqual(Q.classify_field(title), expected, title)

    def test_priority_fields(self):
        self.check("it_support", "IT Support Specialist", "Tier 1 Help Desk Technician", "Technical Support Engineer", "Systems Administrator", "IT Administrator")
        self.check("customer_support", "Customer Support Specialist", "Support Agent (Remote)", "Billing Support Specialist", "Client Services Representative", "CX Escalation Specialist")
        self.check("cloud_support", "Cloud Support Engineer", "AWS Support Associate", "Associate Linux Support Engineer", "NOC Technician", "Junior DevOps Engineer")
        self.check("other", "KYC Analyst", "Real-Time Analyst")

    def test_unrelated_titles_are_dropped(self):
        self.check(None, "Senior Recruiter", "Product Manager", "Account Executive", "Senior Backend Engineer, Core DevOps",
                   "GCP Data Engineer", "Making it work: engineer", "Salesforce (Sales Cloud) Sales Lead", "")

    def test_language_in_title(self):
        job = {"title": "Customer Support Agent (German)", "eligibility": "Worldwide", "salary_monthly_usd": 1500}
        self.assertEqual(Q.match_job(job)["other_language"], "german")
        self.assertIsNone(Q.match_job(dict(job, title="Customer Support Agent (Arabic)"))["other_language"])

    def test_senior_cloud_scores_lower(self):
        base = {"eligibility": "Worldwide", "salary_monthly_usd": 3000}
        score = lambda title: Q.match_job(dict(base, title=title))["score"]
        self.assertLess(score("Senior Cloud Support Engineer"), score("Cloud Support Engineer"))


class PostingKey(unittest.TestCase):
    key = staticmethod(lambda company, title: Q.posting_key({"company": company, "title": title}))

    def test_same_posting_on_two_boards(self):
        self.assertEqual(self.key("Acme Inc.", "Support Agent (Remote)"), self.key("ACME", "Support Agent"))

    def test_region_and_level_are_different_jobs(self):
        self.assertNotEqual(self.key("Acme", "Support Engineer (EMEA)"), self.key("Acme", "Support Engineer (AMER)"))
        self.assertNotEqual(self.key("Acme", "IT Support L1"), self.key("Acme", "IT Support L2"))


class History(unittest.TestCase):
    def test_new_then_not_listed(self):
        h = {}
        job = {"title": "Support", "company": "A", "url": "u", "source": "Jobicy"}
        new, gone = Q.update_history(h, [dict(job)], {"Jobicy"}, "t1")
        self.assertEqual(len(new), 1)
        new, gone = Q.update_history(h, [dict(job)], {"Jobicy"}, "t2")
        self.assertEqual(new, [])
        new, gone = Q.update_history(h, [], {"Jobicy"}, "t3")
        self.assertEqual(len(gone), 1)

    def test_failed_source_does_not_close(self):
        h = {}
        Q.update_history(h, [{"title": "S", "company": "A", "url": "u", "source": "Jobicy"}], {"Jobicy"}, "t1")
        _, gone = Q.update_history(h, [], set(), "t2")
        self.assertEqual(gone, [])


if __name__ == "__main__":
    unittest.main()
