# CareerOS — International Job Tracker

A responsive personal job-search dashboard for an Egypt-based candidate.

## Target criteria
- Fully remote roles only (exclude hybrid and on-site).
- Employer explicitly accepts applicants based in Egypt, or explicitly states worldwide eligibility including Egypt.
- Published/verified compensation of at least **USD 600 per month**.

## MVP features
- Dashboard statistics and application pipeline.
- Add, search, filter, and delete job opportunities.
- Track Saved, Ready to apply, Applied, Interview, Offer, Rejected, and Not a fit.
- Qualification indicator based on remote status, Egypt eligibility, and monthly salary.
- Company directory and CSV export.
- Browser-local persistence with localStorage.
- Responsive desktop and mobile interface.

## Run locally
Open `index.html` in a modern browser. Optional local server:

```bash
python -m http.server 8000
```
Then visit http://localhost:8000.

## Deploy with GitHub Pages
1. Open repository **Settings → Pages**.
2. Under Build and deployment, select **GitHub Actions**.
3. The included workflow deploys the static site after pushes to `main`.
4. Find the public URL in Settings → Pages.

## Scope and safety
This MVP is a tracker, **not a live job scraper** and it does not submit applications. Add only genuine job postings and keep the original employer/ATS URL. Do not mark a job qualified unless its original listing confirms all target criteria. Data is stored only in the current browser; it does not sync between devices. Never store passwords, API keys, passport details, or sensitive application documents in this public repository.

## Planned next steps
- Verified job-source ingestion and duplicate detection.
- CV/job-description matching with evidence.
- Tailored CV and cover-letter drafting.
- Secure backend and cross-device synchronization.
- Human-confirmed application workflow; never submit without explicit approval.
