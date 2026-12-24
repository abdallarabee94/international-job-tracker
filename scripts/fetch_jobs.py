#!/usr/bin/env python3
"""Fetch public remote-job feeds, normalize records, and preserve source attribution."""
import json, re, sys, time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qualify as Q

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "jobs.json"
HISTORY = ROOT / "data" / "job_history.json"
SUMMARY = ROOT / "data" / "daily_summary.json"
MATCHES = ROOT / "data" / "matches.json"
DAILY_NEW_LIMIT = 20
KEYWORDS = ("customer support","technical support","fintech","trading support","it support","help desk","service desk","customer operations","kyc","onboarding","back office","operations analyst","rtm analyst","reporting analyst","data analyst","application support","cloud support","system administrator","devops","technical account manager","customer service","support specialist","support engineer")

MAX_AGE_DAYS = 45
MATCH_MIN_SCORE = 40
SOURCES = (
    {"name":"Remotive","url":"https://remotive.com/remote-jobs"},
    {"name":"Remote OK","url":"https://remoteok.com"},
    {"name":"Jobicy","url":"https://jobicy.com/remote-jobs"},
    {"name":"We Work Remotely","url":"https://weworkremotely.com"},
    {"name":"Himalayas","url":"https://himalayas.app/jobs"},
)
SOURCE_HOME = {s["name"]:s["url"] for s in SOURCES}

def get_text(url):
    req = Request(url, headers={"User-Agent":"CareerOS-JobTracker/1.0"})
    with urlopen(req, timeout=35) as response:
        return response.read().decode("utf-8")

def get_json(url):
    return json.loads(get_text(url))

def clean(v):
    return re.sub(r"\s+"," ",str(v or "")).strip()

def make(source,title,company,location,salary,url,date,desc,tags,sid):
    title,company=clean(title),clean(company)
    if not title or not company or not url or not Q.classify_field(title): return None
    return {"id":f"{source.lower().replace(' ','-')}-{sid or abs(hash(url))}","title":title,"company":company,
      "location":clean(location) or "Remote — location not specified","salary_text":clean(salary),
      "salary_monthly_usd":None,"work":"Fully remote",
      "eligibility":None,"_location_raw":location,"_desc_raw":desc,"published_at":str(date or "").replace("Z","+00:00"),
      "url":url,"source":source,"source_home":SOURCE_HOME[source],
      "source_id":str(sid or ""),"description_excerpt":re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",desc or ""))[:500],
      "tags":[clean(t) for t in (tags or []) if clean(t)][:12]}

def fetch_remotive():
    data=get_json("https://remotive.com/api/remote-jobs?limit=500")
    out=[]
    for j in data.get("jobs",[]):
        x=make("Remotive",j.get("title"),j.get("company_name"),j.get("candidate_required_location"),j.get("salary"),j.get("url"),j.get("publication_date"),j.get("description"),[j.get("category",""),j.get("job_type","")],j.get("id"))
        if x: out.append(x)
    return out

def fetch_remoteok():
    data=get_json("https://remoteok.com/api")
    out=[]
    for j in data if isinstance(data,list) else []:
        if not isinstance(j,dict) or not j.get("position"): continue
        x=make("Remote OK",j.get("position"),j.get("company"),j.get("location"),j.get("salary"),j.get("url"),j.get("date"),j.get("description"),j.get("tags",[]),j.get("id"))
        if x: out.append(x)
    return out

def fetch_jobicy():
    # Latest jobs, plus the two categories that hold the target fields.
    # Slugs come from https://jobicy.com/api/jobs?get=industries ("admin" is DevOps & Infrastructure).
    found={}
    for query in ({}, {"industry":"supporting"}, {"industry":"admin"}):
        data=get_json("https://jobicy.com/api/jobs?"+urlencode({"count":100,**query}))
        for j in data.get("jobs",[]): found.setdefault(j.get("id"),j)
    out=[]
    for j in found.values():
        currency=clean(j.get("salaryCurrency")).upper()
        period=clean(j.get("salaryPeriod")).lower()
        smin=j.get("salaryMin")
        smax=j.get("salaryMax")
        salary=""
        if currency=="USD" and smin:
            salary=f"$ {smin} - $ {smax or smin} {period}"
        tags=(j.get("jobIndustry") or [])+(j.get("jobType") or [])+[j.get("jobLevel","")]
        description=j.get("jobDescription") or j.get("jobExcerpt") or ""
        x=make("Jobicy",j.get("jobTitle"),j.get("companyName"),j.get("jobGeo"),salary,j.get("url"),j.get("pubDate"),description,tags,j.get("id"))
        if x:
            out.append(x)
    return out

def recent(date):
    return date is None or date >= datetime.now(timezone.utc)-timedelta(days=MAX_AGE_DAYS)

def parse_wwr(xml):
    out=[]
    for item in ET.fromstring(xml).iter("item"):
        text=lambda tag: clean(item.findtext(tag))
        company,_,title=text("title").partition(": ")
        try: date=parsedate_to_datetime(text("pubDate"))
        except (TypeError,ValueError): date=None
        if date and date.tzinfo is None: date=date.replace(tzinfo=timezone.utc)
        if not recent(date): continue
        region=text("region")
        location="Worldwide" if region.lower()=="anywhere in the world" else region
        url=text("link") or text("guid")
        x=make("We Work Remotely",title,company,location,"",url,date.isoformat() if date else "",item.findtext("description"),[text("category"),text("type")],url.rstrip("/").rsplit("/",1)[-1])
        if x: out.append(x)
    return out

def fetch_weworkremotely():
    out=[]
    for category in ("remote-customer-support-jobs","remote-devops-sysadmin-jobs"):
        out.extend(parse_wwr(get_text(f"https://weworkremotely.com/categories/{category}.rss")))
    return out

# Himalayas filters by country, so every result is open to Egypt or has no country limit.
HIMALAYAS_QUERIES=("customer support","technical support","IT support","help desk","cloud support","system administrator")
HIMALAYAS_PAGES=2

def parse_himalayas(jobs):
    out=[]
    for j in jobs:
        places=[p.get("name","") if isinstance(p,dict) else str(p) for p in (j.get("locationRestrictions") or [])]
        # An empty list means open worldwide (Himalayas API docs). Long lists are shortened, keeping Egypt visible.
        if len(places)>6 and "Egypt" in places: location=f"Egypt and {len(places)-1} other countries"
        else: location=", ".join(places) or "Worldwide"
        stamp=j.get("pubDate")
        if stamp: stamp=stamp/1000 if stamp>1e11 else stamp
        date=datetime.fromtimestamp(stamp,timezone.utc) if stamp else None
        if not recent(date): continue
        salary=""
        if clean(j.get("currency")).upper()=="USD" and j.get("minSalary"):
            period={"annual":"yearly"}.get(j.get("salaryPeriod") or "annual",j.get("salaryPeriod"))
            # Fortnightly pay has no conversion rule here, so it stays unpublished rather than guessed.
            if period in ("yearly","monthly","weekly","hourly"): salary=f"$ {j['minSalary']} - $ {j.get('maxSalary') or j['minSalary']} {period}"
        x=make("Himalayas",j.get("title"),j.get("companyName"),location,salary,j.get("applicationLink") or j.get("guid"),date.isoformat() if date else "",j.get("description") or j.get("excerpt"),(j.get("parentCategories") or [])+[clean(j.get("employmentType"))],clean(j.get("guid")).rstrip("/").rsplit("/",1)[-1])
        if x: out.append(x)
    return out

def fetch_himalayas():
    found={}
    for query in HIMALAYAS_QUERIES:
        for page in range(1,HIMALAYAS_PAGES+1):
            jobs=get_json("https://himalayas.app/jobs/api/search?"+urlencode({"q":query,"country":"EG","sort":"recent","page":page})).get("jobs",[])
            for j in jobs: found.setdefault(j.get("guid"),j)
            if not jobs: break
            time.sleep(1)
    return parse_himalayas(found.values())

AUTO_SOURCES=tuple(SOURCE_HOME)

def enrich(job):
    """Recompute eligibility, salary, qualification and match for a listing."""
    loc=job.pop("_location_raw",None); desc=job.pop("_desc_raw",None)
    automated=job.get("source") in AUTO_SOURCES or str(job.get("id","")).startswith("ats-")
    if automated:
        status,evidence=Q.classify_eligibility(loc if loc is not None else job.get("location"),desc if desc is not None else job.get("description_excerpt"),job.get("title"))
        job["eligibility"]=status; job["eligibility_evidence"]=evidence
        job["salary_text"]=Q.plain(job.get("salary_text"))
        job["description_excerpt"]=Q.plain(job.get("description_excerpt"))[:700]
        sal=Q.normalize_salary(job.get("salary_text"),default_period="yearly" if (job.get("source") in ("Remotive","Remote OK") or str(job.get("id","")).startswith("ats-")) else None)
        job["salary_monthly_usd"]=sal["min"] if sal else None
        job["salary_range_monthly_usd"]={"min":sal["min"],"max":sal["max"]} if sal else None
        job["salary_assumption"]=sal["assumption"] if sal else ("Salary not published." if not job.get("salary_text") else "Salary is not in USD or has no clear pay period; not converted.")
    else:
        job.setdefault("salary_assumption","Manually reviewed listing; see salary_text.")
    job["field"]=Q.classify_field(job.get("title")) or "other"
    job["qualification"]=Q.qualify(job)
    job["match"]=Q.match_job(job)
    job["listing_status"]="open" if not job.get("stale") else "stale (source unavailable today)"
    return job

def completeness(job):
    """Which copy of the same posting to keep: most facts first, then the employer's own page."""
    fields=("salary_monthly_usd","published_at","description_excerpt","eligibility_evidence")
    return (sum(bool(job.get(k)) for k in fields), job.get("source") not in AUTO_SOURCES)

def matches_payload(jobs, now):
    """Open jobs in the three priority fields that Egypt is not ruled out of. This is the short
    list other trackers read; it holds public listing data only, never application history."""
    keep=[j for j in jobs if j["field"] in Q.PRIORITY_FIELDS and j["eligibility"]!="Not eligible"
          and j["match"]["score"]>=MATCH_MIN_SCORE and not j["match"].get("other_language")
          and (not j["salary_monthly_usd"] or j["salary_monthly_usd"]>=Q.MIN_MONTHLY_USD)]
    cols=("id","title","company","field","location","url","source","published_at","first_seen_at","is_new","eligibility","eligibility_evidence","salary_text","salary_monthly_usd")
    return {"schema_version":1,"fetched_at":now.isoformat(),
      "note":"Check the shared application ledger before applying: one application per job, whatever the CV.",
      "count":len(keep),"by_field":{f:sum(j["field"]==f for j in keep) for f in Q.PRIORITY_FIELDS},
      "jobs":[{c:j.get(c) for c in cols}|{"qualified":j["qualification"]["qualified"],"match_score":j["match"]["score"],"missing_skills":j["match"]["missing_skills"]} for j in keep]}

def main():
    now=datetime.now(timezone.utc)
    jobs=[]; errors=[]; ok_sources=set()
    for name,fn in (("Remotive",fetch_remotive),("Remote OK",fetch_remoteok),("Jobicy",fetch_jobicy),("We Work Remotely",fetch_weworkremotely),("Himalayas",fetch_himalayas)):
        try:
            jobs.extend(fn()); ok_sources.add(name)
        except Exception as exc: errors.append({"source":name,"error":str(exc)[:240]})
    # Public ATS jobs discovered from the 162-company directory.
    ats_path = ROOT / "data" / "ats_jobs.json"
    if ats_path.exists():
        try:
            ats_payload = json.loads(ats_path.read_text(encoding="utf-8"))
            ats_jobs = ats_payload.get("jobs", [])
            jobs.extend(ats_jobs)  # ATS boards are rate-limited; never auto-close their listings.
        except Exception as exc:
            errors.append({"source":"Company ATS feeds","error":str(exc)[:240]})
    # Curated employer/ATS listings are maintained separately so daily feed refreshes never erase them.
    curated_path = ROOT / "data" / "curated_jobs.json"
    if curated_path.exists():
        try:
            curated = json.loads(curated_path.read_text(encoding="utf-8"))
            jobs.extend(curated.get("jobs", []))
        except Exception as exc:
            errors.append({"source":"Curated employer listings","error":str(exc)[:240]})
    # If a public feed fails today, keep its previously published listings (marked stale)
    # instead of silently dropping them.
    failed={e["source"] for e in errors}&set(AUTO_SOURCES)
    if failed and OUT.exists():
        try:
            prev=json.loads(OUT.read_text(encoding="utf-8")).get("jobs",[])
            for old in prev:
                if old.get("source") in failed:
                    old=dict(old); old["stale"]=True
                    old["_location_raw"]=old.get("location"); old["_desc_raw"]=old.get("description_excerpt")
                    jobs.append(old)
        except Exception as exc:
            errors.append({"source":"Previous feed","error":str(exc)[:240]})
    jobs=[enrich(j) for j in jobs]
    # Deduplicate by canonical URL first, then by company + title.
    by_url={}
    for job in jobs:
        by_url.setdefault(Q.canonical_url(job.get("url")),job)
    unique={}
    for job in by_url.values():
        key=Q.posting_key(job)
        old=unique.get(key)
        if old is None or completeness(job)>completeness(old): unique[key]=job
    final=list(unique.values())
    history={}
    if HISTORY.exists():
        try: history=json.loads(HISTORY.read_text(encoding="utf-8"))
        except Exception: history={}
    elif OUT.exists():
        # Seed first-seen dates from the previously published feed.
        try:
            prev=json.loads(OUT.read_text(encoding="utf-8"))
            seed=prev.get("fetched_at") or now.isoformat()
            history={"listings":{Q.dedupe_key(j):{"first_seen_at":j.get("first_seen_at") or seed,"last_seen_at":seed,"status":"open","title":j.get("title"),"company":j.get("company"),"url":j.get("url"),"source":j.get("source")} for j in prev.get("jobs",[])}}
        except Exception: history={}
    new_keys,closed_keys=Q.update_history(history,final,ok_sources,now.isoformat())
    new_set=set(new_keys)
    for job in final: job["is_new"]=Q.dedupe_key(job) in new_set
    final.sort(key=lambda x:(x["qualification"]["qualified"],x["match"]["score"],x.get("published_at","")),reverse=True)
    qualified=[j for j in final if j["qualification"]["qualified"]]
    new_qualified=[j for j in qualified if j["is_new"]][:DAILY_NEW_LIMIT]
    count=lambda key:{k:sum(1 for j in final if key(j)==k) for k in sorted({key(j) for j in final})}
    payload={"schema_version":2,"fetched_at":now.isoformat(),"job_count":len(final),
      "qualified_count":len(qualified),"new_count":len(new_keys),
      "sources":list(SOURCES),
      "errors":errors,"jobs":final[:1200]}
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding="utf-8")
    matches=matches_payload(final,now)
    MATCHES.write_text(json.dumps(matches,ensure_ascii=False,indent=2),encoding="utf-8")
    HISTORY.write_text(json.dumps(history,ensure_ascii=False,indent=1),encoding="utf-8")
    cairo=now.astimezone(ZoneInfo("Africa/Cairo"))
    summary={"generated_at":now.isoformat(),"cairo_date":cairo.date().isoformat(),"cairo_time":cairo.strftime("%H:%M"),
      "total_listings":len(final),"qualified":len(qualified),"new_listings":len(new_keys),
      "new_qualified":len(new_qualified),"no_longer_listed_since_last_run":len(closed_keys),
      "by_source":count(lambda j:j.get("source")),"by_field":count(lambda j:j["field"]),"matches":matches["count"],"by_eligibility":count(lambda j:j.get("eligibility")),
      "by_match":count(lambda j:j["match"]["decision"]),
      "top_new_qualified":[{"id":j["id"],"title":j["title"],"company":j["company"],"url":j["url"],"salary_monthly_usd":j["salary_monthly_usd"],"eligibility":j["eligibility"],"match_score":j["match"]["score"]} for j in new_qualified],
      "no_longer_listed":[history["listings"][k] | {"key":k} for k in closed_keys][:100],
      "source_errors":errors,
      "note":"New listings are counted once, on the first day they are seen. Zero qualified means no listing met all three rules."}
    SUMMARY.write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"Saved {len(final)} listings; {len(qualified)} qualified; {len(new_keys)} new; {len(closed_keys)} no longer listed; source errors: {len(errors)}")

if __name__=="__main__": main()
