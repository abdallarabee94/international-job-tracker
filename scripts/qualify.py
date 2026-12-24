#!/usr/bin/env python3
"""Qualification, salary normalization, match scoring and history tracking for CareerOS.

Every decision here is evidence-based: a listing is only "qualified" when its own
text shows fully remote work, Egypt (or truly worldwide) eligibility, and a
published USD salary of at least MIN_MONTHLY_USD per month. Anything unclear is
reported as "Unverified" rather than guessed.
"""
import re
from datetime import datetime, timezone
from html import unescape

MIN_MONTHLY_USD = 600
HOURS_PER_MONTH = 40 * 52 / 12  # 173.33 — full-time assumption for hourly pay
WEEKS_PER_MONTH = 52 / 12       # 4.33

# Candidate profile used for matching. Only skills the candidate actually has.
PROFILE_SKILLS = {
    "customer support": ("customer support", "customer service", "support specialist", "support representative", "support agent"),
    "technical support": ("technical support", "tech support", "troubleshoot", "tier 1", "tier 2", "l1", "l2"),
    "fintech": ("fintech", "financial services", "financial technology", "banking", "payments", "payment"),
    "forex / cfd": ("forex", "fx ", "cfd", "brokerage", "broker", "trading platform", "trading"),
    "crypto": ("crypto", "cryptocurrency", "blockchain", "bitcoin", "web3", "digital assets", "exchange"),
    "deposits & withdrawals": ("deposit", "withdrawal", "funding"),
    "kyc / aml": ("kyc", "aml", "know your customer", "anti-money laundering", "compliance checks", "onboarding"),
    "mt4 / mt5": ("mt4", "mt5", "metatrader"),
    "zendesk": ("zendesk",),
    "freshdesk": ("freshdesk",),
    "jira": ("jira",),
    "crm": ("crm", "salesforce service", "hubspot service"),
    "live chat": ("live chat", "chat support", "chat"),
    "email support": ("email support", "email", "tickets"),
    "ticket management": ("ticket", "ticketing", "help desk", "helpdesk", "service desk"),
    "complaint handling": ("complaint", "dispute", "escalation"),
    "reporting": ("reporting", "documentation", "reports"),
    "sla / kpi": ("sla", "kpi", "csat", "first response"),
    "microsoft 365": ("microsoft 365", "office 365", "o365", "m365"),
    "google workspace": ("google workspace", "g suite", "gsuite"),
    "dns / domains / hosting": ("dns", "web hosting", "domain management", "cpanel"),
    "user & access administration": ("user accounts", "account provisioning", "access management", "two-factor", "2fa", "mfa", "password reset"),
}

# Skills that a listing may require and the candidate's CV does not list.
GAP_SKILLS = {
    "Python": r"\bpython\b", "SQL": r"\bsql\b", "AWS": r"\baws\b|amazon web services", "Azure": r"\bazure\b",
    "GCP": r"\bgcp\b|google cloud", "Kubernetes": r"\bkubernetes\b|\bk8s\b", "Docker": r"\bdocker\b",
    "Terraform": r"\bterraform\b", "Linux administration": r"\blinux\b", "Networking (TCP/IP)": r"tcp/ip|\bnetworking\b",
    "Active Directory": r"active directory", "Salesforce": r"\bsalesforce\b", "Intercom": r"\bintercom\b",
    "HubSpot": r"\bhubspot\b", "Power BI": r"power ?bi", "Tableau": r"\btableau\b",
    "JavaScript": r"\bjavascript\b", "API / REST debugging": r"\bapi(s)?\b|\brest\b", "SSO / SAML": r"\bsso\b|\bsaml\b",
    "Workforce management tools": r"\b(nice iex|verint|aspect|calabrio)\b", "ITIL": r"\bitil\b",
}

ROLE_TIERS = (
    (30, ("customer support", "customer service", "support specialist", "support representative", "support agent",
          "client support", "player support", "technical support", "tech support", "payments support", "fintech support",
          "kyc", "onboarding specialist", "back office", "customer operations", "customer care", "client services",
          "member support", "account support", "support associate", "help desk", "helpdesk", "service desk",
          "it support", "it specialist", "it technician", "desktop support", "support technician", "application support",
          "support engineer", "support analyst", "cloud support", "hosting support", "customer experience specialist",
          "customer experience associate", "customer experience agent", "client services")),
    (22, ("cloud operations", "cloud administrator", "noc ", "it administrator", "operations specialist",
          "operations associate", "operations analyst", "rtm", "real time analyst", "real-time analyst", "workforce",
          "reporting analyst", "business operations", "client experience", "customer experience", "trust and safety",
          "trust & safety", "fraud analyst", "compliance analyst", "aml analyst")),
    (12, ("system administrator", "sysadmin", "devops", "data analyst", "cloud engineer", "technical account manager",
          "implementation specialist", "solutions specialist")),
)
# Titles that mention a target keyword (e.g. "KYC", "Support") but are a different job family.
NON_TARGET_TITLE = re.compile(r"\b(product manager|program manager|project manager|account executive|sales|marketing|recruiter|designer|counsel|attorney|lawyer|trader)\b", re.I)
# Search fields, checked in this order. "IT" is matched in capitals only, so "make it work" does not count.
FIELD_LABELS = {"cloud_support": "Cloud Support", "it_support": "IT Support", "customer_support": "Customer Support", "other": "Other target roles"}
PRIORITY_FIELDS = ("it_support", "customer_support", "cloud_support")
FIELD_PATTERNS = (
    ("cloud_support", re.compile(
        r"\bcloud\b.{0,25}\b(support|operations|ops|administrator|technician|engineer|specialist)\b"
        r"|\b(support|operations)\b.{0,25}\bcloud\b"
        r"|\b(aws|azure|gcp|linux|kubernetes)\b.{0,25}\b(support|administrator|engineer|specialist)\b"
        r"|\bsupport\b.{0,25}\b(aws|azure|gcp|linux|kubernetes)\b"
        r"|\b(hosting|infrastructure|platform) (support|operations|technician|administrator)\b"
        r"|\bnoc\b|\bdevops\b", re.I)),
    ("it_support", re.compile(
        r"\b(?-i:IT)\b.{0,20}\b(support|help ?desk|service desk|specialist|technician|administrator|analyst|engineer|officer|operations|associate)\b"
        r"|\binformation technology\b.{0,30}\b(support|help ?desk|specialist|technician|administrator|engineer)\b"
        r"|\bhelp ?desk\b|\bservice desk\b|\bdesktop support\b|\bdeskside\b|\bend[- ]user support\b"
        r"|\b(technical|tech|application|applications|software|product|systems?|network|msp) support\b"
        r"|\bsupport (engineer|technician)\b|\bsystems? administrator\b|\bsys ?admin\b", re.I)),
    ("customer_support", re.compile(
        r"\b(customer|client|user|member|player|guest|merchant|community|publisher|seller|patient|payments?|billing|fintech|trading|crypto) (support|services?|care|happiness)\b"
        r"|\b(customer|client) (experience|operations|solutions|success) (specialist|representative|agent|associate|advisor|coordinator|analyst)\b"
        r"|\bcx (specialist|agent|associate|representative|escalation)\b"
        r"|\bsupport (specialist|representative|agent|associate|advisor|advocate|analyst|coordinator|consultant|expert|hero)\b"
        r"|\b(live )?chat (support|agent|operator)\b|\b(call|contact) cent(er|re)\b", re.I)),
    ("other", re.compile(
        r"\bkyc\b|\baml\b|\bonboarding (specialist|associate|analyst|support)\b|\bback office\b"
        r"|\boperations (specialist|associate|analyst|coordinator)\b|\brtm\b|\breal[- ]time analyst\b|\bworkforce\b"
        r"|\b(reporting|data|fraud|compliance|risk operations) analyst\b|\btrust (&|and) safety\b|\btechnical account manager\b", re.I)),
)
# A language named in the title is a requirement ("Support Agent (German)"). Arabic and English are the candidate's own.
TITLE_LANGUAGE = re.compile(r"\b(german|french|spanish|portuguese|italian|dutch|japanese|korean|mandarin|cantonese|chinese|turkish|russian|polish|hebrew|vietnamese|thai|indonesian|swedish|norwegian|danish|finnish|greek|czech|hungarian|romanian|ukrainian|hindi)\b|\bfr/en\b|\ben/fr\b", re.I)
SENIOR_MISMATCH = re.compile(r"\b(director|vice president|vp|head of|chief|principal|staff engineer|architect|tech lead)\b", re.I)
SENIOR_CLOUD = re.compile(r"\b(senior|sr|snr|staff|lead|manager|iii)\b", re.I)
HEAVY_ENGINEERING = re.compile(r"\b(software engineer|backend|frontend|full[- ]?stack|developer|machine learning|data engineer|security engineer|sre)\b", re.I)
EXTRA_LANGUAGE = re.compile(r"\b(fluent|native|proficien\w*|business[- ]level)\b[^.]{0,40}\b(german|french|spanish|portuguese|italian|dutch|japanese|korean|mandarin|chinese|turkish|russian|polish|hebrew|vietnamese|thai|indonesian)\b|\b(german|french|spanish|portuguese|italian|dutch|japanese|korean|mandarin|turkish|russian|polish)\b[^.]{0,25}\b(required|fluent|native|mandatory|speaker)\b", re.I)
SECTOR = re.compile(r"\b(fintech|forex|cfd|crypto\w*|blockchain|broker\w*|trading|payments?|financial services|bank\w*|exchange|wallet)\b", re.I)

EGYPT_EXCLUDED = re.compile(r"(not available|cannot hire|can't hire|unable to hire|not eligible|not hiring)\s+(in|from)\s+egypt|excluding egypt|except egypt|egypt is not supported", re.I)
EGYPT_ACCEPTED = re.compile(r"\begypt(ian)?\b|\bcairo\b|\balexandria\b")
EGYPT_ACCEPTED_DESC = re.compile(r"\b(based in|located in|residents? of|applicants? from|applicants? in|hire in|hiring in|candidates in|candidates from)\s+(egypt|cairo)\b", re.I)
WORLDWIDE_LOC = re.compile(r"\b(worldwide|anywhere|global(ly)?|any location|all countries|world ?wide)\b", re.I)
# Employer text that overrides a country list shown by the ATS (e.g. Workable requires
# picking countries, so some fully distributed employers add a note to ignore them).
LOCATION_OVERRIDE_DESC = re.compile(r"(disregard|ignore) the listed (countries|locations)|listed (countries|locations) (are|were) (included )?only (due to|for) system|candidates can be based anywhere in the world|welcome applicants from anywhere in the world", re.I)
WORLDWIDE_DESC = re.compile(r"\b(work from anywhere in the world|anywhere in the world|hire (globally|worldwide|anywhere)|open to candidates (worldwide|globally|from any country)|from any country)\b", re.I)
REGION_INCLUDES_EGYPT = re.compile(r"\b(emea|mena|middle east|africa|north africa|gmt\s*\+\s*[23]|eet|cet)\b", re.I)
DESC_RESTRICTED = re.compile(
    r"\b(must (be|reside|live)|only (accept|consider)|open only to|candidates must be|applicants must be)\b[^.]{0,40}\b(united states|u\.s\.|usa|us|canada|united kingdom|uk|europe|eu|australia|latam|latin america|india|philippines|brazil|mexico)\b"
    r"|\b(authori[sz]ed|eligible|legally able) to work in the (us|u\.s\.|united states|uk|united kingdom|eu|european union|canada)\b"
    r"|\b(us|u\.s\.|usa|uk|eu|canada)[- ]based (candidates|applicants) only\b", re.I)
GENERIC_LOCATION_WORDS = re.compile(r"\b(remote|fully|100%|work from home|wfh|location|not|specified|unknown|n/?a|anywhere|worldwide|global|globally|first|team|distributed|country|eligibility|by|employer|—|-)\b", re.I)


def clean(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


def plain(html):
    # Unescape first: some ATS APIs (Greenhouse) send HTML as &lt;p&gt; entities.
    return clean(unescape(re.sub(r"<[^>]+>", " ", unescape(str(html or "")))))


def classify_field(title):
    """Return the search field a job title belongs to, or None when it is not a target role.

    Titles only: descriptions mention "support" or "onboarding" in almost every listing,
    which is what used to fill the feed with unrelated jobs."""
    text = clean(title)
    if not text or NON_TARGET_TITLE.search(text):
        return None
    if HEAVY_ENGINEERING.search(text) and not re.search(r"\bsupport\b", text, re.I):
        return None
    for field, pattern in FIELD_PATTERNS:
        if pattern.search(text):
            return field
    return None


TITLE_US_ONLY = re.compile(r"\b(us|usa|u\.s\.)[- ](remote|only|based)\b|\b(remote|only)[-, (]+(us|usa|u\.s\.)(?![a-z])", re.I)


def classify_eligibility(location, description, title=""):
    """Return (status, evidence). status ∈ Egypt accepted | Worldwide | Not eligible | Unverified."""
    loc, desc = clean(location), plain(description)
    low_loc = loc.lower()
    if EGYPT_EXCLUDED.search(desc) or EGYPT_EXCLUDED.search(loc):
        return "Not eligible", "Listing explicitly excludes Egypt."
    us_only = TITLE_US_ONLY.search(clean(title))
    if us_only:
        return "Not eligible", f"Job title limits it to the United States: “{us_only.group(0)}”."
    if EGYPT_ACCEPTED.search(low_loc):
        return "Egypt accepted", f"Location names Egypt: “{loc}”."
    if EGYPT_ACCEPTED_DESC.search(desc):
        return "Egypt accepted", "Description explicitly accepts candidates in Egypt."
    restricted_desc = DESC_RESTRICTED.search(desc)
    override = LOCATION_OVERRIDE_DESC.search(desc)
    if override and not restricted_desc:
        return "Worldwide", f"Employer text overrides the listed locations: “{override.group(0)[:90]}”."
    leftover = GENERIC_LOCATION_WORDS.sub(" ", low_loc)
    leftover = re.sub(r"[^a-z]+", " ", leftover).strip()
    if WORLDWIDE_LOC.search(low_loc) and not leftover:
        if restricted_desc:
            return "Not eligible", f"Location says worldwide but description restricts: “{restricted_desc.group(0)[:90]}”."
        return "Worldwide", f"Location is “{loc}” with no country restriction."
    if leftover:
        if REGION_INCLUDES_EGYPT.search(low_loc):
            return "Unverified", f"Region “{loc}” may include Egypt; confirm with the employer."
        return "Not eligible", f"Location is restricted to “{loc}”, which does not include Egypt."
    if restricted_desc:
        return "Not eligible", f"Description restricts location: “{restricted_desc.group(0)[:90]}”."
    if WORLDWIDE_DESC.search(desc):
        return "Worldwide", "Description says the role is open worldwide."
    return "Unverified", "Listing says remote but does not state which countries are eligible."


def normalize_salary(text, default_period=None):
    """Return dict(min, max, period, assumption) in monthly USD, or None if not USD / unparseable."""
    raw = clean(text)
    if not raw or not re.search(r"\bUSD\b|US\$|\$", raw, re.I):
        return None
    if re.search(r"\b(EUR|GBP|CAD|AUD|INR|€|£)\b", raw) and not re.search(r"\bUSD\b|US\$", raw):
        return None
    nums = []
    for m in re.finditer(r"(?:US\$|\$|USD)?\s*(\d[\d,]*(?:\.\d+)?)\s*(k)?\b", raw, re.I):
        try:
            n = float(m.group(1).replace(",", "")) * (1000 if m.group(2) else 1)
        except ValueError:
            continue
        if n >= 1:
            nums.append(n)
    if not nums:
        return None
    low = raw.lower()
    if re.search(r"hour|/hr|hourly|per hr", low):
        period, factor = "hourly", HOURS_PER_MONTH
        assumption = "Hourly rate × 173.33 h/month (40 h/week full-time)."
    elif re.search(r"week|weekly", low):
        period, factor = "weekly", WEEKS_PER_MONTH
        assumption = "Weekly pay × 4.33 weeks/month."
    elif re.search(r"month|/mo\b|monthly", low):
        period, factor, assumption = "monthly", 1, "Published as monthly pay."
    elif re.search(r"year|annual|annually|/yr|per annum|p\.a\.", low):
        period, factor, assumption = "yearly", 1 / 12, "Annual salary ÷ 12."
    elif default_period == "yearly" and min(nums) >= 10000:
        period, factor = "yearly", 1 / 12
        assumption = "No period stated; source publishes annual figures, so ÷ 12 (assumption)."
    else:
        return None
    lo, hi = min(nums[:2]), max(nums[:2])
    return {"min": round(lo * factor, 2), "max": round(hi * factor, 2), "period": period, "assumption": assumption}


def match_job(job):
    """Score 0–100 against the candidate profile. Conservative by design."""
    title = clean(job.get("title")).lower()
    hay = " ".join([title, plain(job.get("description_excerpt")), " ".join(job.get("tags") or [])]).lower()
    score, strengths, weaknesses = 0, [], []

    role_points = 0
    for points, words in ROLE_TIERS:
        if any(w in title for w in words):
            role_points = points
            break
    if not role_points and classify_field(job.get("title")) in PRIORITY_FIELDS:
        role_points = 22
    if role_points and NON_TARGET_TITLE.search(title):
        role_points = 0
        weaknesses.append("Different job family (product / sales / marketing / recruiting) despite a matching keyword.")
    if role_points:
        strengths.append("Job title matches a target role family.")
    else:
        weaknesses.append("Job title is outside the target role families.")
    score += role_points

    matched = [name for name, words in PROFILE_SKILLS.items() if any(w in hay for w in words)]
    score += min(len(matched) * 4, 24)
    if matched:
        strengths.append("Skills in listing that match your CV: " + ", ".join(matched[:8]) + ".")

    if SECTOR.search(hay):
        score += 12
        strengths.append("FinTech / trading / crypto / payments sector matches your 8+ years.")

    gaps = [name for name, pattern in GAP_SKILLS.items() if re.search(pattern, hay, re.I)]
    score -= min(len(gaps) * 3, 12)

    if SENIOR_MISMATCH.search(title):
        score -= 15
        weaknesses.append("Seniority (director / architect / lead) is above the profile.")
    if SENIOR_CLOUD.search(title) and classify_field(job.get("title")) == "cloud_support":
        score -= 15
        weaknesses.append("Senior cloud / DevOps level; your cloud experience is junior.")
    if HEAVY_ENGINEERING.search(title) and "support" not in title:
        score -= 20
        weaknesses.append("Software-engineering role; your CV is support-focused.")
    lang = TITLE_LANGUAGE.search(title) or EXTRA_LANGUAGE.search(hay)
    if lang:
        score -= 25
        weaknesses.append(f"Requires another language: “{lang.group(0)[:60]}”.")

    elig = job.get("eligibility")
    if elig in ("Egypt accepted", "Worldwide"):
        score += 12
        strengths.append(f"Location eligibility: {elig}.")
    elif elig == "Unverified":
        score += 4
        weaknesses.append("Egypt eligibility is not confirmed.")
    else:
        score -= 25
        weaknesses.append("Not open to Egypt-based candidates.")

    monthly = job.get("salary_monthly_usd")
    if monthly and monthly >= MIN_MONTHLY_USD:
        score += 10
        strengths.append(f"Published pay ≈ ${monthly:,.0f}/month.")
    elif monthly:
        score -= 10
        weaknesses.append(f"Published pay ≈ ${monthly:,.0f}/month is below $600.")
    else:
        weaknesses.append("Salary not published.")

    if re.search(r"\b(est|eastern time|pst|pacific time|us hours|us time ?zone)\b", hay):
        weaknesses.append("US working hours required (you confirmed you can work US hours).")

    score = max(0, min(100, score))
    if not role_points:
        score = min(score, 40)
    decision = "Strong Match" if score >= 70 else "Possible Match" if score >= 45 else "Weak Match"
    return {"score": score, "decision": decision, "other_language": lang.group(0)[:60] if lang else None, "strengths": strengths, "weaknesses": weaknesses,
            "missing_skills": gaps, "matched_skills": matched}


def qualify(job):
    remote = job.get("work") == "Fully remote"
    egypt = job.get("eligibility") in ("Egypt accepted", "Worldwide")
    monthly = job.get("salary_monthly_usd")
    salary_ok = bool(monthly) and monthly >= MIN_MONTHLY_USD
    reasons = []
    if not remote:
        reasons.append("Not confirmed as fully remote.")
    if not egypt:
        reasons.append("Egypt eligibility: " + (job.get("eligibility") or "Unverified") + ".")
    if not monthly:
        reasons.append("No published USD salary.")
    elif not salary_ok:
        reasons.append(f"Salary ≈ ${monthly:,.0f}/month is below ${MIN_MONTHLY_USD}.")
    return {"qualified": remote and egypt and salary_ok,
            "checks": {"fully_remote": remote, "egypt_eligible": egypt, "salary_ok": salary_ok},
            "reasons": reasons}


def canonical_url(url):
    u = clean(url).split("#")[0]
    u = re.sub(r"\?.*$", "", u)
    return u.rstrip("/").lower()


def dedupe_key(job):
    return re.sub(r"[^a-z0-9]+", "", (clean(job.get("company")) + "|" + clean(job.get("title"))).lower())


COMPANY_SUFFIX = re.compile(r"\b(inc|llc|ltd|limited|gmbh|corp|corporation|co|plc|bv|sa|ag)\b\.?", re.I)
TITLE_NOISE = re.compile(r"\b(fully|100%|remote|worldwide|global|anywhere|work from home|wfh|full[- ]time|m/f/d|f/m/d|m/w/d)\b", re.I)


def posting_key(job):
    """Looser than dedupe_key: the same posting copied by two boards, e.g. "Acme Inc." /
    "Support Agent (Remote)" and "Acme" / "Support Agent". Region and level stay, because
    "Support Engineer (EMEA)" and "Support Engineer (AMER)" are different jobs."""
    company = COMPANY_SUFFIX.sub(" ", clean(job.get("company")))
    title = TITLE_NOISE.sub(" ", clean(job.get("title")))
    return re.sub(r"[^a-z0-9]+", "", (company + "|" + title).lower())


def update_history(history, jobs, ok_sources, now=None):
    """Track first/last seen per listing. Mark listings missing from a source that
    succeeded this run as "not_listed" (likely closed/expired; feeds only show recent
    jobs, so this is a signal to re-check, not proof). Returns (new_keys, not_listed_keys)."""
    now = now or datetime.now(timezone.utc).isoformat()
    entries = history.setdefault("listings", {})
    new_keys, seen = [], set()
    for job in jobs:
        key = dedupe_key(job)
        seen.add(key)
        entry = entries.get(key)
        if entry is None or entry.get("status") == "not_listed":
            if entry is None:
                new_keys.append(key)
            entry = entries.setdefault(key, {"first_seen_at": now})
            entry["status"] = "open"
            entry.pop("not_listed_since", None)
        entry.update({"last_seen_at": now, "title": job.get("title"), "company": job.get("company"),
                      "url": job.get("url"), "source": job.get("source")})
        job["first_seen_at"] = entry["first_seen_at"]
        job["last_seen_at"] = now
    closed = []
    for key, entry in entries.items():
        if key in seen or entry.get("status") == "not_listed":
            continue
        if entry.get("source") in ok_sources:
            # The source answered but no longer lists this job: likely closed or expired.
            entry["status"] = "not_listed"
            entry["not_listed_since"] = now
            closed.append(key)
    history["updated_at"] = now
    return new_keys, closed
