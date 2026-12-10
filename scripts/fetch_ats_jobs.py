#!/usr/bin/env python3
"""Discover public Greenhouse, Lever and Ashby boards from the company directory and import remote roles."""
import concurrent.futures, json, re, time
from html import unescape
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parents[1]
COMPANIES = ROOT / "data" / "companies.json"
WATCHLIST = ROOT / "data" / "ats_watchlist.json"
OUT = ROOT / "data" / "ats_jobs.json"
KEYWORDS = ("customer support","technical support","fintech","trading support","it support","help desk","service desk","customer operations","kyc","onboarding","back office","operations analyst","rtm analyst","reporting analyst","data analyst","application support","cloud support","system administrator","devops","technical account manager","customer service","support specialist","support engineer")
HEADERS = {"User-Agent": "CareerOS-International-Job-Tracker/1.0 (+public job-board discovery)"}

def request_with_retry(req, timeout=15, attempts=4):
    last_error = None
    for attempt in range(attempts):
        try:
            with urlopen(req, timeout=timeout) as response:
                return response.read()
        except HTTPError as exc:
            last_error = exc
            if exc.code not in (429, 500, 502, 503, 504) or attempt == attempts - 1:
                raise
            retry_after = exc.headers.get("Retry-After", "")
            try:
                delay = min(30, max(1, int(retry_after)))
            except (TypeError, ValueError):
                delay = min(20, 2 ** attempt)
            time.sleep(delay)
        except (URLError, TimeoutError) as exc:
            last_error = exc
            if attempt == attempts - 1:
                raise
            time.sleep(min(12, 2 ** attempt))
    raise last_error

def get(url, timeout=15):
    req = Request(url, headers=HEADERS)
    raw = request_with_retry(req, timeout=timeout)
    return raw.decode("utf-8", "replace"), url

def post_json(url, payload, timeout=15):
    req = Request(url, data=json.dumps(payload).encode("utf-8"), headers={**HEADERS, "Content-Type":"application/json", "Accept":"application/json"}, method="POST")
    raw = request_with_retry(req, timeout=timeout)
    return json.loads(raw.decode("utf-8", "replace"))

def clean(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()

def plain(value):
    # Greenhouse returns job content as escaped HTML (&lt;p&gt;…), so unescape before
    # stripping tags; otherwise tags and entities leak into salary text and excerpts.
    text = unescape(str(value or ""))
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", text))).strip()

def role_match(title, description):
    text = (clean(title) + " " + plain(description)).lower()
    return any(word in text for word in KEYWORDS)

def board_refs(html, final_url):
    text = unescape(html).replace("\\/", "/").replace("\\u002F", "/") + "\n" + final_url
    refs = set()
    for match in re.finditer(r"https?://(?:job-boards|boards)(?:\.eu)?\.greenhouse\.io/([a-z0-9_-]+)", text, re.I):
        refs.add(("Greenhouse", match.group(1), "global"))
    for match in re.finditer(r"https?://jobs(?:\.eu)?\.lever\.co/([a-z0-9_-]+)", text, re.I):
        refs.add(("Lever", match.group(1), "eu" if "jobs.eu.lever.co" in match.group(0).lower() else "global"))
    for match in re.finditer(r"https?://jobs\.ashbyhq\.com/([a-z0-9_-]+)", text, re.I):
        refs.add(("Ashby", match.group(1), "global"))
    for match in re.finditer(r"https?://(?:careers|jobs)\.smartrecruiters\.com/([a-z0-9_-]+)", text, re.I):
        refs.add(("SmartRecruiters", match.group(1), "global"))
    for match in re.finditer(r"https?://apply\.workable\.com/([a-z0-9_-]+)", text, re.I):
        refs.add(("Workable", match.group(1), "global"))
    for match in re.finditer(r"https?://([a-z0-9_-]+)\.workable\.com(?:/|$)", text, re.I):
        refs.add(("Workable", match.group(1), "global"))
    for match in re.finditer(r"https?://([a-z0-9_-]+)\.wd(\d+)\.myworkdayjobs\.com/([a-z]{2}-[A-Z]{2}/)?([a-zA-Z0-9_-]+)", text, re.I):
        refs.add(("Workday", "|".join((match.group(1), "wd"+match.group(2), match.group(4))), "global"))
    # SuccessFactors career portals are recorded for manual review; tenant-specific APIs vary.
    for match in re.finditer(r"https?://((?:career|jobs)\d*\.successfactors\.[a-z.]+)(/[\w./-]*)?", text, re.I):
        refs.add(("SAP SuccessFactors", match.group(1) + (match.group(2) or ""), "global"))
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
    patterns = (r"(?:US\$|\$)\s*([\d,]+(?:\.\d+)?)\s*(k)?", r"\bUSD\s*([\d,]+(?:\.\d+)?)\s*(k)?")
    for pattern in patterns:
        for m in re.finditer(pattern, text, re.I):
            digits = m.group(1).replace(",", "")
            if not re.search(r"\d", digits):
                continue
            n = float(digits) * (1000 if m.group(2) else 1)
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
    if any(x in desc for x in ("not available in egypt", "excluding egypt", "cannot hire in egypt", "not eligible in egypt", "egypt is not supported")):
        return "Not eligible"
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
    # Match on the job title only: employer descriptions often mention "fintech" for every role.
    if not title or not url or not role_match(title, ""):
        return None
    if not is_fully_remote(location, description, workplace):
        return None
    if isinstance(date, (int, float)) or (isinstance(date, str) and date.isdigit()):
        date = datetime.fromtimestamp(int(date) / 1000, timezone.utc).isoformat()  # Lever uses epoch ms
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

def fetch_smartrecruiters(slug, company):
    payload = json.loads(get(f"https://api.smartrecruiters.com/v1/companies/{slug}/postings?limit=100&offset=0")[0])
    out = []
    for item in payload.get("content", []):
        if not role_match(item.get("name"), ""):
            continue
        try:
            detail = json.loads(get(f"https://api.smartrecruiters.com/v1/companies/{slug}/postings/{item.get('id')}")[0])
        except Exception:
            detail = item
        loc_obj = detail.get("location") or item.get("location") or {}
        location = loc_obj.get("fullLocation") or ", ".join(str(loc_obj.get(k,"")) for k in ("city","region","country")) or ""
        job_ad = detail.get("jobAd") or {}
        if isinstance(job_ad, dict):
            sections = job_ad.get("sections") or []
            desc = " ".join(str(x.get("text","") if isinstance(x, dict) else x) for x in sections)
        elif isinstance(job_ad, str):
            desc = job_ad
        else:
            desc = ""
        desc = desc or detail.get("description") or detail.get("jobDescription") or ""
        salary = detail.get("salary") or detail.get("compensation") or ""
        url = detail.get("applyUrl") or detail.get("jobAdUrl") or item.get("applyUrl") or item.get("jobAdUrl")
        rec = normalize(company, "SmartRecruiters", detail.get("name") or item.get("name"), location, desc, url, detail.get("releasedDate") or item.get("releasedDate"), salary, job_id=item.get("id"))
        if rec: out.append(rec)
    return out

def fetch_workable(slug, company):
    payload = json.loads(get(f"https://www.workable.com/api/accounts/{slug}?details=true")[0])
    out = []
    for item in payload.get("jobs", []):
        loc = item.get("location") or {}
        location = loc if isinstance(loc, str) else ", ".join(str(loc.get(k,"")) for k in ("city","region","country"))
        remote = item.get("telecommuting") is True
        if remote: location = "Remote"
        salary = item.get("salary") or {}
        if isinstance(salary, dict):
            currency = clean(salary.get("salary_currency") or salary.get("currency")).upper()
            low, high = salary.get("salary_from"), salary.get("salary_to")
            period = salary.get("salary_unit") or salary.get("period") or ""
            if currency == "USD" and low:
                salary_text = f"US$ {low} - US$ {high or low} {period}"
            else:
                salary_text = " ".join(str(v) for v in salary.values())
        else:
            salary_text = str(salary or "")
        desc = item.get("description") or item.get("full_description") or item.get("short_description") or ""
        url = item.get("url") or item.get("application_url")
        rec = normalize(company, "Workable", item.get("title"), location, desc, url, item.get("created_at"), salary_text, "Remote" if remote else "", item.get("shortcode") or item.get("id"))
        if rec: out.append(rec)
    return out

def fetch_workday(ref, company):
    tenant, wd, site = ref.split("|", 2)
    host = f"https://{tenant}.{wd}.myworkdayjobs.com"
    endpoint = f"{host}/wday/cxs/{tenant}/{site}/jobs"
    out, offset, total = [], 0, 0
    while offset == 0 or offset < min(total, 200):
        payload = post_json(endpoint, {"limit":20,"offset":offset,"searchText":"","appliedFacets":{}})
        postings = payload.get("jobPostings", [])
        total = int(payload.get("total", len(postings)) or 0)
        if not postings: break
        for item in postings:
            title = item.get("title") or item.get("jobTitle")
            if not role_match(title, ""): continue
            external = item.get("externalPath") or ""
            try:
                detail = json.loads(get(host + f"/wday/cxs/{tenant}/{site}" + external)[0])
                info = detail.get("jobPostingInfo") or detail
            except Exception:
                info = item
            desc = info.get("jobDescription") or info.get("description") or ""
            location = info.get("location") or item.get("locationsText") or item.get("location") or ""
            url = info.get("externalUrl") or (host + external if external else "")
            rec = normalize(company, "Workday", info.get("title") or title, location, desc, url, info.get("postedOn") or item.get("postedOn"), info.get("salary") or "", info.get("workplaceType"), info.get("jobPostingId") or item.get("bulletFields"))
            if rec: out.append(rec)
        offset += len(postings)
        if len(postings) < 20: break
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
    origin = {key: "Company directory (162)" for key in discovered}
    if WATCHLIST.exists():
        for board in json.loads(WATCHLIST.read_text(encoding="utf-8")).get("boards", []):
            key = (board["provider"], board["slug"], board.get("region", "global"))
            if key not in discovered:
                discovered[key] = board["company"]
                origin[key] = "Remote-friendly watchlist"
    jobs, api_errors, board_status = [], [], []
    for (provider, slug, region), company in sorted(discovered.items()):
        before = len(jobs)
        try:
            if provider == "Greenhouse": jobs.extend(fetch_greenhouse(slug, company))
            elif provider == "Lever": jobs.extend(fetch_lever(slug, company, region))
            elif provider == "Ashby": jobs.extend(fetch_ashby(slug, company))
            elif provider == "SmartRecruiters": jobs.extend(fetch_smartrecruiters(slug, company))
            elif provider == "Workable": jobs.extend(fetch_workable(slug, company))
            elif provider == "Workday":
                # Use Workday's public CXS jobs endpoint when available. If a tenant
                # blocks anonymous access, record the error and keep its board link.
                jobs.extend(fetch_workday(slug, company))
            elif provider == "SAP SuccessFactors":
                api_errors.append({"company": company, "provider": provider, "board": slug, "error": "Detected SAP SuccessFactors career portal; tenant-specific public APIs are not assumed. Kept for manual review; no authentication or access controls are bypassed."})
            ok = provider != "SAP SuccessFactors"
            board_status.append({"company": company, "provider": provider, "board": slug, "origin": origin.get((provider, slug, region)), "ok": ok, "matching_jobs": len(jobs) - before})
        except Exception as exc:
            api_errors.append({"company": company, "provider": provider, "board": slug, "error": clean(exc)[:200]})
            board_status.append({"company": company, "provider": provider, "board": slug, "origin": origin.get((provider, slug, region)), "ok": False, "matching_jobs": 0, "error": clean(exc)[:120]})
        # Workday tenants commonly rate-limit public CXS endpoints; stagger requests.
        time.sleep(1.0 if provider == "Workday" else 0.25)
    unique = {}
    for job in jobs:
        key = (job["company"].lower(), job["title"].lower(), job["url"])
        unique[key] = job
    result = {
        "schema_version": 1, "fetched_at": datetime.now(timezone.utc).isoformat(),
        "companies_scanned": len(companies), "ats_boards_discovered": len(discovered),
        "jobs_found": len(unique), "jobs": sorted(unique.values(), key=lambda x: x.get("published_at", ""), reverse=True),
        "discovered_boards": [{"provider": p, "board": slug, "region": region, "company": name} for (p, slug, region), name in sorted(discovered.items())],
        "scan_errors": scan_errors[:100], "api_errors": api_errors, "board_status": board_status,
        "checked_at_by_company": {c.get("name"): datetime.now(timezone.utc).isoformat() for c in companies}
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Scanned {len(companies)} companies; found {len(discovered)} ATS boards and {len(unique)} matching fully remote jobs; errors: {len(scan_errors)} page scans, {len(api_errors)} ATS APIs")

if __name__ == "__main__":
    main()
