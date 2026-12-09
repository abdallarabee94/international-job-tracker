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
- Company directory and CSV export.\n- Multi-CV library for PDF, DOCX, and TXT originals (stored locally in the browser with IndexedDB).\n- Job-specific tailored CV drafts linked to saved opportunities, with editable text and TXT export.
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
The site includes a scheduled public-feed importer for Remotive, Remote OK, and Jobicy (refreshed once daily by GitHub Actions). It filters by target job-family keywords, preserves original listing links and source attribution, normalizes clearly stated USD salaries where possible, and labels country/salary uncertainty instead of treating it as eligible. It does not scrape employer websites or guarantee every vacancy is current. It does not submit applications. Add only genuine job postings and keep the original employer/ATS URL. Do not mark a job qualified unless its original listing confirms all target criteria. Job and application data is stored in localStorage; CV files and tailored drafts are stored in IndexedDB in the current browser. Neither syncs between devices. Uploaded CVs are not sent to a server. PDF, DOCX, and TXT text is extracted in the browser using PDF.js and Mammoth where selectable text is available; scanned PDFs require OCR. Original files and tailored drafts are stored locally in IndexedDB. Tailored drafts currently download as TXT. Never store passwords, API keys, passport details, or sensitive application documents in this public repository.

## Planned next steps
- Expand verified job-source ingestion to additional providers and employer ATS feeds.
- CV/job-description matching with evidence.
- Automatic PDF/DOCX text extraction and polished DOCX/PDF export.\n- AI-assisted job-to-CV matching and evidence-based tailoring suggestions.
- Secure backend and cross-device synchronization.
- Human-confirmed application workflow; never submit without explicit approval.
