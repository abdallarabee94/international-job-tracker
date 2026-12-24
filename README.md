# CareerOS — International Job Tracker

A bilingual (English / Arabic), responsive personal job-search workspace for an Egypt-based candidate. The project is a static web app hosted on GitHub Pages. Every code update is checked by the repository validation workflow before release review.

## Search criteria

- Fully remote roles only.
- Employer explicitly accepts applicants residing in Egypt, or clearly states worldwide eligibility that includes Egypt.
- Published / verified compensation of at least **USD 600 per month**.
- Target roles include Customer Support, Technical Support, FinTech / Trading Platform Support, IT Support, Help Desk / Service Desk, Customer Operations, KYC / Onboarding, Back Office, Operations / RTM / Reporting Analyst, Application Support, Cloud Support, Junior System Administrator, and Junior DevOps.
- Unverified listings are kept separate from qualified opportunities. The tracker does not submit applications.

## Application workspace

- Dashboard with opportunity counts and application pipeline.
- Add, edit status, search, filter, and delete saved opportunities.
- Track Saved, Ready to apply, Applied, Interview, Offer, Rejected, and Not a fit.
- Qualification check based on remote status, Egypt eligibility, and normalized monthly salary.
- Company directory (162 employers across 18 countries, verified against the source PDF, with sector and sector filter), discovered ATS board links, and a searchable employer-direct ATS vacancy feed.
- CSV export of tracked opportunities.
- Multiple CV library for PDF, DOCX, and TXT files (stored locally in the browser using IndexedDB).
- Browser-side PDF / DOCX text extraction where supported; scanned PDFs may require OCR.
- Job-specific CV drafts linked to opportunities. Original CVs remain unchanged; users edit and verify every claim.
- CV previews can be printed or saved as PDF using the browser print dialog. Original uploaded files can be downloaded.
- CV text backup and restore. The JSON backup does not include original binary file contents.
- Arabic (default) / English interface, RTL / LTR layout, dark / light themes, and accent-color customization.
- Application counts per tailored CV version.

### No duplicate applications

`duplicates.js` allows one application per job, whatever CV is used. A job is the same when its link matches, or when company and title match after removing words such as "Inc." and "Remote". A close title at the same company (another level or region) asks for confirmation. Applications made elsewhere can be loaded from a ledger file on the Applications page. That file stays in the browser. Never commit it: this repository is public.

## Automated discovery

### Daily scan at 08:00 Cairo time

`.github/workflows/daily-pipeline.yml` runs the scan once a day, starting at **08:00 Africa/Cairo**. GitHub can delay scheduled runs by hours or drop them, so the workflow has several triggers off the hour (05:07, 05:37, 06:07, 06:37 UTC, with backups at 08:17, 11:17 and 15:17 UTC). `scripts/schedule_gate.py` decides by the real time, not by the trigger: the first trigger at or after 08:00 Cairo that finds no scan since then runs it, and every other trigger that day skips. A trigger that arrives late after midnight only runs if the previous day's scan was missed, so it never takes the place of the next 08:00 scan. Manual runs always go ahead. In one run it:

1. Scans company ATS boards (`scripts/fetch_ats_jobs.py`; a blocked site does not stop the run).
2. Fetches the public feeds and qualifies every listing (`scripts/fetch_jobs.py` + `scripts/qualify.py`).
3. Commits `data/jobs.json`, `data/matches.json`, `data/job_history.json` and `data/daily_summary.json`.
4. Deploys GitHub Pages (commits made by the workflow token do not trigger `deploy.yml`, so the pipeline deploys itself).

Each listing gets: Egypt eligibility with the evidence sentence, salary normalized to monthly USD with the stated assumption (annual / 12, hourly x 173.33), a qualification result with reasons, a conservative match score (Strong / Possible / Weak) with strengths, weaknesses and missing skills, and first-seen / last-seen dates. A listing is "new" only on the first day it is seen. Listings that disappear from a source that answered are marked `not_listed` in the history (a signal to re-check, not proof of closure). If a source fails, its previous listings are kept and marked stale.

Only target roles are kept, judged by the job title. Each one gets a `field`: `it_support`, `customer_support`, `cloud_support` or `other` (KYC, operations, reporting). A title that asks for another language, such as "Support Agent (German)", loses points.

`data/matches.json` is the short list for other trackers: open jobs in the three support fields, not ruled out for Egypt, with a score of at least 40. It contains public listing data only.

`data/daily_summary.json` holds the day's counts and up to 20 new qualified listings. If nothing qualifies, it says 0.

### Public job feeds

`scripts/fetch_jobs.py` normalizes public listings from:

- Remotive
- Remote OK
- Jobicy (latest jobs, plus its Customer Support and DevOps & Infrastructure categories)
- We Work Remotely (Customer Support and DevOps / Sysadmin RSS feeds, last 45 days)
- Himalayas (searches limited to jobs open to Egypt, last 45 days)
- Employer ATS results stored in `data/ats_jobs.json`
- Manually reviewed employer listings stored in `data/curated_jobs.json`

The app loads the published `data/jobs.json` cache. Users can refresh the cache in the UI or manually run the workflow. Feed records preserve original listing URLs and source attribution.

### Company ATS discovery

The daily pipeline runs `scripts/fetch_ats_jobs.py` and checks the official career pages in `data/companies.json` (162 employers). Automated public job imports support Greenhouse, Lever, Ashby, SmartRecruiters, and Workable. Workday and SAP SuccessFactors career portals are also discovered and recorded for manual review when access is blocked or tenant APIs are not standardized; the scanner does not bypass anti-bot or authentication controls.

The Sources page reports the latest scan timestamp, companies scanned, boards discovered, ATS jobs imported, and scan issues / blocked boards.

### Important verification limits

- A discovered ATS board is not proof that it contains a suitable vacancy.
- A remote label alone does not prove that Egypt is an eligible work location.
- Salary must be published or independently verified before a listing can qualify.
- Feed freshness and availability depend on the upstream source and scheduled workflow.
- The system does not promise a fixed number of qualifying jobs. It must show zero when no listing meets all rules.
- No job application is submitted automatically. Review each employer page and apply manually.

## Run locally

Open `index.html` in a modern browser, or start a local server:

```bash
python -m http.server 8000
```

Then visit http://localhost:8000.

## GitHub Pages deployment

1. Open repository **Settings → Pages**.
2. Select **GitHub Actions** as the deployment source.
3. The workflow in `.github/workflows/deploy.yml` publishes the static site after pushes to `main`.
4. Open the repository's **Actions** tab to inspect deployment status.

## Workflows

- `daily-pipeline.yml`: daily scan from 08:00 Cairo (time-based gate in `scripts/schedule_gate.py`), qualify, commit, deploy.
- `deploy.yml`: publish the web app to GitHub Pages after code pushes.
- `fetch-jobs.yml`: manual public job-feed refresh.
- `scan-company-ats.yml`: manual company ATS discovery.
- `validate.yml`: JavaScript, Python, JSON checks and unit tests (`tests/`) on pushes and pull requests.

## Privacy and security

- CV files, extracted CV text, and application notes are stored in the user's browser, not committed to this public repository.
- Do not put passwords, API keys, passport details, or sensitive identity documents in the repository.
- Browser-local CV data is device / browser specific. Export a text backup before clearing browser storage or changing devices.
- External job links open the original employer or job-board listing. Always verify the role before sharing personal information.
