#!/usr/bin/env python3
"""Discover public Greenhouse, Lever and Ashby boards from the company directory and import remote roles."""
import concurrent.futures, json, re, time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parents[1]
COMPANIES = ROOT / "data" / "companies.json"
OUT = ROOT / "data" / "ats_jobs.json"
KEYWORDS = ("customer support","technical support","fintech","trading support","it support","help desk","service desk","customer operations","kyc","onboarding","back office","operations analyst","rtm analyst","reporting analyst","data analyst","application support","cloud support","system administrator","devops","technical account manager","customer service","support specialist","support engineer")
HEADERS = {"User-Agent": "CareerOS-International-Job-Tracker/1.0 (+public job-board discovery)"}

def get(url, timeout=15):
    req = Request(url, headers=HEADERS)
    with urlopen(req, timeout=timeout) as response:
        return response.read().decode("utf-8", "replace"), response.geturl()

def clean(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()

def plain(value):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", str(value or ""))).strip()

def role_match(title, description):
    text = (clean(title) + " " + plain(description)).lower()
    return any(word in text for word in KEYWORDS)

def board_refs(html, final_url):
    text = html + "\n" + final_url
    refs = set()
    for match in re.finditer(r"https?://(?:job-boards|boards)(?:\.eu)?\.greenhouse\.io/([a-z0-9_-]+)", text, re.I):
        refs.add(("Greenhouse", match.group(1), "global"))
    for match in re.finditer(r"https?://jobs(?:\.eu)?\.lever\.co/([a-z0-9_-]+)", text, re.I):
        refs.add(("Lever", match.group(1), "eu" if "jobs.eu.lever.co" in match.group(0).lower() else "global"))
    for match in re.finditer(r"https?://jobs\.ashbyhq\.com/([a-z0-9_-]+)", text, re.I):
        refs.add(("Ashby", match.group(1), "global"))
    for match in re.finditer(r"greenhouse\.io/embed/job_board\?[^\"'\s>]*for=([a-z0-9_-]+)", text, re.I):
        refs.add(("Greenhouse", match.group(1), "global"))
    return refs

def inspect_company(company):
    url = clean(company.get("careersUrl"))
    if not url.startswith("https://"):
        return company, set(), "non_https_careers_url"
    try:
        html, final_url = get(url, timeout=12)
        return company, board_refs(html, final_url), ""
    except Exception as exc:
        return company, set(), clean(exc)[:180]

def salary_from_description(description):
    text = plain(description)
    patterns = [
        r"(?:salary|compensation|pay|base pay|base salary)[^.$]{0,80}(?:US\$|\$)\s*[\d,]+(?:\.\d+)?(?:\s*k)?[^.\n]{0,100}",
        r"(?:US\$|\$)\s*[\d,]+(?:\.\d+)?(?:\s*k)?\s*(?:-|–|to)\s*(?:US\$|\$)?\s*[\d,]+(?:\.\d+)?(?:\s*k)?[^.\n]{0,60}"
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.I)
        if match:
            snippet = match.group(0).strip()
            if re.search(r"\b(USD|per year|annual|annually|per month|monthly|hourly|per hour)\b|\$", snippet, re.I):
                return snippet[:180]
    return ""

def salary_monthly(raw):
    text = clean(raw)
    if not text:
        return None
    if not re.search(r"\bUSD\b|US\$|\$", text, re.I):
        return None
    nums = []
    for m in re.finditer(r"(?:US\$|\$)\s*([\d,]+(?:\.\d+)?)\s*(k)?", text, re.I):
        n = float(m.group(1).replace(",", "")) * (1000 if m.group(2) else 1)
        if n > 0:
            nums.append(n)
    if not nums:
        return None
    low = text.lower()
    n = min(nums)
    if any(x in low for x in ("hour", "/hr", "hourly")):
        return round(n * 40 * 52 / 12, 2)
    if any(x in low for x in ("month", "/mo", "monthly")):
        return round(n, 2)
    if any(x in low for x in ("year", "annual", "annually", "/yr", "per annum")):
        return round(n / 12, 2)
    return None

def classify_eligibility(location, description):
    loc, desc = clean(location).lower(), plain(description).lower()
    if any(x in loc for x in ("egypt", "cairo")) or re.search(r"\b(residents? of|based in|located in|applicants? from|applicants? in|hire in)\s+egypt\b", desc):
        return "Egypt accepted"
    if any(x in loc for x in ("worldwide", "global", "anywhere", "remote - anywhere")):
        return "Worldwide"
    if re.search(r"\b(worldwide|work from anywhere|anywhere in the world|global remote)\b", desc):
        return "Worldwide"
    restricted = ("us only","usa only","united states only","canada only","uk only","europe only","eu only","australia only","asia only","north america only")
    if any(x in loc for x in restricted):
        return "Not eligible"
    return "Unverified"

def is_fully_remote(location, description, workplace=None):
    wp = clean(workplace).lower()
    loc = clean(location).lower()
    desc = plain(description).lower()
    if wp:
        if wp in ("remote", "fully remote"):
            return True
        if wp in ("hybrid", "on-site", "onsite", "on site"):
            return False
    if any(x in loc for x in ("hybrid", "on-site", "onsite", "on site")):
        return False
    if "remote" in loc and "hybrid" not in loc:
        return True
    if re.search(r"\b(fully remote|100% remote|remote position|remote role|remote work|work remotely|remote-first)\b", desc) and not re.search(r"\b(hybrid|on-site|onsite)\b", desc):
        return True
    return False

def normalize(company, provider, title, location, description, url, date, salary, workplace=None, job_id=""):
    title, description = clean(title), plain(description)
    if not title or not url or not role_match(title, description):
        return None
    if not is_fully_remote(location, description, workplace):
        return None
    salary = clean(salary) or salary_from_description(description)
    monthly = salary_monthly(salary)
    return {
        "id": f"ats-{provider.lower()}-{job_id or abs(hash(url))}",
        "title": title, "company": clean(company), "location": clean(location) or "Remote — location not specified",
        "salary_text": clean(salary), "salary_monthly_usd": monthly, "work": "Fully remote",
        "eligibility": classify_eligibility(location, description),
        "eligibility_evidence": "ATS location/description only; Egypt eligibility is unverified unless explicitly stated.",
        "published_at": clean(date), "url": url, "source": provider + " — Official ATS",
        "source_home": url.split("/").pop(0) if False else url,
        "source_id": str(job_id), "description_excerpt": description[:700],
        "tags": ["ATS", provider]
    }

def fetch_greenhouse(slug, company):
    data, _ = get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true")
    payload = json.loads(data)
    out = []
    for job in payload.get("jobs", []):
        loc = (job.get("location") or {}).get("name", "")
        desc = job.get("content", "")
        record = normalize(company, "Greenhouse", job.get("title"), loc, desc, job.get("absolute_url"), job.get("updated_at"), "", job_id=job.get("id"))
        if record: out.append(record)
    return out

def fetch_lever(slug, company, region):
    host = "https://api.eu.lever.co" if region == "eu" else "https://api.lever.co"
    data, _ = get(f"{host}/v0/postings/{slug}?mode=json")
    payload = json.loads(data)
    out = []
    for job in payload if isinstance(payload, list) else []:
        cats = job.get("categories") or {}
        loc = cats.get("location", "")
        desc = job.get("descriptionPlain") or job.get("description") or ""
        workplace = job.get("workplaceType") or ""
        salary = job.get("salaryRange") or job.get("salaryDescription") or ""
        if isinstance(salary, dict):
            salary = " ".join(str(v) for v in salary.values())
        record = normalize(company, "Lever", job.get("text"), loc, desc, job.get("hostedUrl") or job.get("applyUrl"), job.get("createdAt"), salary, workplace, job.get("id"))
        if record: out.append(record)
    return out

def fetch_ashby(slug, company):
    data, _ = get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true")
    payload = json.loads(data)
    out = []
    for job in payload.get("jobs", []):
        loc = job.get("location", "")
        desc = job.get("descriptionPlain") or job.get("descriptionHtml") or ""
        comp = job.get("compensation") or {}
        salary = comp.get("scrapeableCompensationSalarySummary") or comp.get("compensationTierSummary") or ""
        wp = job.get("workplaceType") or ("Remote" if job.get("isRemote") and "hybrid" not in loc.lower() else "")
        record = normalize(company, "Ashby", job.get("title"), loc, desc, job.get("jobUrl") or job.get("applyUrl"), job.get("publishedAt"), salary, wp, job.get("id"))
        if record: out.append(record)
    return out

def main():
    companies = json.loads(COMPANIES.read_text(encoding="utf-8")).get("companies", [])
    discovered, scan_errors = {}, []
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        for company, refs, error in pool.map(inspect_company, companies):
            for provider, slug, region in refs:
                key = (provider, slug, region)
                discovered.setdefault(key, company.get("name", ""))
            if error:
                scan_errors.append({"company": company.get("name"), "error": error})
    jobs, api_errors = [], []
    for (provider, slug, region), company in sorted(discovered.items()):
        try:
            if provider == "Greenhouse": jobs.extend(fetch_greenhouse(slug, company))
            elif provider == "Lever": jobs.extend(fetch_lever(slug, company, region))
            elif provider == "Ashby": jobs.extend(fetch_ashby(slug, company))
        except Exception as exc:
            api_errors.append({"company": company, "provider": provider, "board": slug, "error": clean(exc)[:200]})
        time.sleep(0.15)
    unique = {}
    for job in jobs:
        key = (job["company"].lower(), job["title"].lower(), job["url"])
        unique[key] = job
    result = {
        "schema_version": 1, "fetched_at": datetime.now(timezone.utc).isoformat(),
        "companies_scanned": len(companies), "ats_boards_discovered": len(discovered),
        "jobs_found": len(unique), "jobs": sorted(unique.values(), key=lambda x: x.get("published_at", ""), reverse=True),
        "discovered_boards": [{"provider": p, "board": slug, "region": region, "company": name} for (p, slug, region), name in sorted(discovered.items())],
        "scan_errors": scan_errors[:100], "api_errors": api_errors
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Scanned {len(companies)} companies; found {len(discovered)} ATS boards and {len(unique)} matching fully remote jobs; errors: {len(scan_errors)} page scans, {len(api_errors)} ATS APIs")

if __name__ == "__main__":
    main()
