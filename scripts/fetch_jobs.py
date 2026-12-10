#!/usr/bin/env python3
"""Fetch public remote-job feeds, normalize records, and preserve source attribution."""
import json, re, sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qualify as Q

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "jobs.json"
HISTORY = ROOT / "data" / "job_history.json"
SUMMARY = ROOT / "data" / "daily_summary.json"
DAILY_NEW_LIMIT = 20
KEYWORDS = ("customer support","technical support","fintech","trading support","it support","help desk","service desk","customer operations","kyc","onboarding","back office","operations analyst","rtm analyst","reporting analyst","data analyst","application support","cloud support","system administrator","devops","technical account manager","customer service","support specialist","support engineer")

def get_json(url):
    req = Request(url, headers={"User-Agent":"CareerOS-JobTracker/1.0"})
    with urlopen(req, timeout=35) as response:
        return json.loads(response.read().decode("utf-8"))

def clean(v):
    return re.sub(r"\s+"," ",str(v or "")).strip()

def role_match(title, description, tags):
    hay = " ".join([title or "",description or ""," ".join(tags or [])]).lower()
    return any(k in hay for k in KEYWORDS)

def make(source,title,company,location,salary,url,date,desc,tags,sid):
    title,company=clean(title),clean(company)
    if not title or not company or not url or not role_match(title,desc,tags): return None
    return {"id":f"{source.lower().replace(' ','-')}-{sid or abs(hash(url))}","title":title,"company":company,
      "location":clean(location) or "Remote — location not specified","salary_text":clean(salary),
      "salary_monthly_usd":None,"work":"Fully remote",
      "eligibility":None,"_location_raw":location,"_desc_raw":desc,"published_at":str(date or "").replace("Z","+00:00"),
      "url":url,"source":source,"source_home":{"Remotive":"https://remotive.com","Remote OK":"https://remoteok.com"}.get(source,"https://jobicy.com"),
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
    data=get_json("https://jobicy.com/api/jobs?count=100")
    out=[]
    for j in data.get("jobs",[]):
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
            x["source_home"]="https://jobicy.com"
            out.append(x)
    return out

AUTO_SOURCES=("Remotive","Remote OK","Jobicy")

def enrich(job):
    """Recompute eligibility, salary, qualification and match for a listing."""
    loc=job.pop("_location_raw",None); desc=job.pop("_desc_raw",None)
    automated=job.get("source") in AUTO_SOURCES or str(job.get("id","")).startswith("ats-")
    if automated:
        status,evidence=Q.classify_eligibility(loc if loc is not None else job.get("location"),desc if desc is not None else job.get("description_excerpt"))
        job["eligibility"]=status; job["eligibility_evidence"]=evidence
        job["salary_text"]=Q.plain(job.get("salary_text"))
        job["description_excerpt"]=Q.plain(job.get("description_excerpt"))[:700]
        sal=Q.normalize_salary(job.get("salary_text"),default_period="yearly" if (job.get("source") in ("Remotive","Remote OK") or str(job.get("id","")).startswith("ats-")) else None)
        job["salary_monthly_usd"]=sal["min"] if sal else None
        job["salary_range_monthly_usd"]={"min":sal["min"],"max":sal["max"]} if sal else None
        job["salary_assumption"]=sal["assumption"] if sal else ("Salary not published." if not job.get("salary_text") else "Salary is not in USD or has no clear pay period; not converted.")
    else:
        job.setdefault("salary_assumption","Manually reviewed listing; see salary_text.")
    job["qualification"]=Q.qualify(job)
    job["match"]=Q.match_job(job)
    job["listing_status"]="open" if not job.get("stale") else "stale (source unavailable today)"
    return job

def main():
    now=datetime.now(timezone.utc)
    jobs=[]; errors=[]; ok_sources=set()
    for name,fn in (("Remotive",fetch_remotive),("Remote OK",fetch_remoteok),("Jobicy",fetch_jobicy)):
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
        key=Q.dedupe_key(job)
        old=unique.get(key)
        fields=("salary_monthly_usd","published_at","description_excerpt","eligibility_evidence")
        score=sum(bool(job.get(k)) for k in fields)
        old_score=sum(bool(old.get(k)) for k in fields) if old else -1
        if old is None or score>old_score: unique[key]=job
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
      "sources":[{"name":"Remotive","url":"https://remotive.com/remote-jobs"},{"name":"Remote OK","url":"https://remoteok.com"},{"name":"Jobicy","url":"https://jobicy.com/remote-jobs"}],
      "errors":errors,"jobs":final[:1200]}
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding="utf-8")
    HISTORY.write_text(json.dumps(history,ensure_ascii=False,indent=1),encoding="utf-8")
    cairo=now.astimezone(ZoneInfo("Africa/Cairo"))
    summary={"generated_at":now.isoformat(),"cairo_date":cairo.date().isoformat(),"cairo_time":cairo.strftime("%H:%M"),
      "total_listings":len(final),"qualified":len(qualified),"new_listings":len(new_keys),
      "new_qualified":len(new_qualified),"no_longer_listed_since_last_run":len(closed_keys),
      "by_source":count(lambda j:j.get("source")),"by_eligibility":count(lambda j:j.get("eligibility")),
      "by_match":count(lambda j:j["match"]["decision"]),
      "top_new_qualified":[{"id":j["id"],"title":j["title"],"company":j["company"],"url":j["url"],"salary_monthly_usd":j["salary_monthly_usd"],"eligibility":j["eligibility"],"match_score":j["match"]["score"]} for j in new_qualified],
      "no_longer_listed":[history["listings"][k] | {"key":k} for k in closed_keys][:100],
      "source_errors":errors,
      "note":"New listings are counted once, on the first day they are seen. Zero qualified means no listing met all three rules."}
    SUMMARY.write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"Saved {len(final)} listings; {len(qualified)} qualified; {len(new_keys)} new; {len(closed_keys)} no longer listed; source errors: {len(errors)}")

if __name__=="__main__": main()
