#!/usr/bin/env python3
"""Fetch public remote-job feeds, normalize records, and preserve source attribution."""
import json, re
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "jobs.json"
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

def eligibility(location, description):
    loc=clean(location).lower()
    desc=re.sub(r"\s+"," ",re.sub(r"<[^>]+>"," ",description or "")).lower()
    excluded_regions = ("us only","usa only","united states only","canada only","uk only","united kingdom only","europe only","european union only","oceania only","australia only","latin america only","latam only","asia only","north america only")
    if any(x in loc for x in excluded_regions) or any(x in desc for x in ("not available in egypt","excluding egypt","cannot hire in egypt","not eligible in egypt","us residents only","only available in the united states")):
        return "Not eligible"
    if re.search(r"\begypt(ian)?\b",loc) or re.search(r"\b(based in|located in|residents? of|applicants? from|applicants? in|hire in) egypt\b",desc):
        return "Egypt accepted"
    if any(x in loc for x in ("worldwide","anywhere","global","any location")):
        return "Worldwide"
    restricted_regions = ("united states","usa","u.s.","canada","united kingdom","uk","europe","european union","oceania","australia","latin america","latam","north america","asia")
    if any(x in loc for x in restricted_regions):
        return "Not eligible"
    if re.search(r"\b(worldwide|work from anywhere|anywhere in the world|global remote)\b",desc):
        return "Worldwide"
    return "Unverified"

def monthly_salary(raw, source):
    text=clean(raw)
    if not text or not re.search(r"(USD|US\$|\$)",text,re.I): return None
    vals=[]
    for m in re.finditer(r"(?<![A-Za-z])(?:US\$|\$)?\s*(\d[\d,]*(?:\.\d+)?)\s*(k)?",text,re.I):
        n=float(m.group(1).replace(",",""))*(1000 if m.group(2) else 1)
        if n>0: vals.append(n)
    if not vals: return None
    n=min(vals); low=text.lower()
    if any(x in low for x in ("per month","/month","monthly","a month")): return round(n,2)
    if any(x in low for x in ("per year","/year","yearly","annual","annually","per annum")): return round(n/12,2)
    if source=="Remotive" and n>=7200: return round(n/12,2)
    return None

def make(source,title,company,location,salary,url,date,desc,tags,sid):
    title,company=clean(title),clean(company)
    if not title or not company or not url or not role_match(title,desc,tags): return None
    return {"id":f"{source.lower().replace(' ','-')}-{sid or abs(hash(url))}","title":title,"company":company,
      "location":clean(location) or "Remote — location not specified","salary_text":clean(salary),
      "salary_monthly_usd":monthly_salary(salary,source),"work":"Fully remote",
      "eligibility":eligibility(location,desc),"published_at":str(date or "").replace("Z","+00:00"),
      "url":url,"source":source,"source_home":"https://remotive.com" if source=="Remotive" else "https://remoteok.com",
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

def main():
    jobs=[]; errors=[]
    for name,fn in (("Remotive",fetch_remotive),("Remote OK",fetch_remoteok),("Jobicy",fetch_jobicy)):
        try: jobs.extend(fn())
        except Exception as exc: errors.append({"source":name,"error":str(exc)[:240]})
    # Public ATS jobs discovered from the 162-company directory.
    ats_path = ROOT / "data" / "ats_jobs.json"
    if ats_path.exists():
        try:
            ats_payload = json.loads(ats_path.read_text(encoding="utf-8"))
            jobs.extend(ats_payload.get("jobs", []))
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
    unique={}
    for job in jobs:
        key=re.sub(r"[^a-z0-9]+","",(job["company"]+job["title"]).lower())
        old=unique.get(key)
        score=sum(bool(job.get(k)) for k in ("salary_monthly_usd","published_at","description_excerpt","eligibility"))
        old_score=sum(bool(old.get(k)) for k in ("salary_monthly_usd","published_at","description_excerpt","eligibility")) if old else -1
        if old is None or score>old_score: unique[key]=job
    final=sorted(unique.values(),key=lambda x:x.get("published_at",""),reverse=True)
    payload={"schema_version":1,"fetched_at":datetime.now(timezone.utc).isoformat(),"job_count":len(final),
      "sources":[{"name":"Remotive","url":"https://remotive.com/remote-jobs"},{"name":"Remote OK","url":"https://remoteok.com"},{"name":"Jobicy","url":"https://jobicy.com/remote-jobs"}],
      "errors":errors,"jobs":final[:1200]}
    OUT.parent.mkdir(parents=True,exist_ok=True)
    OUT.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f"Saved {len(payload['jobs'])} matching jobs; source errors: {len(errors)}")

if __name__=="__main__": main()
