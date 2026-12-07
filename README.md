# Reachout — Cold-Emailing Tool (Proofr Assignment)

A lightweight cold-outreach tool for Indian startup founders. Discovery remains static and uses `localStorage`; safe test sending is handled by the optional Python stdlib backend in `lib/reachout_backend.py`.

**Live app:** [cold-emailing-tool-p3zi.vercel.app](https://cold-emailing-tool-p3zi.vercel.app/)<br>
**Repository:** [github.com/Prasad9476/cold-emailing_tool](https://github.com/Prasad9476/cold-emailing_tool)<br>
**Project methodology:** [Google-Docs-ready methodology source](./METHODOLOGY_GOOGLE_DOC.md)

## What It Does

1. **Background** — Paste CV text, upload a PDF/DOCX/TXT resume, or click **Load sample CV**. Extraction pulls name, email, college (with alias normalization like `IITB` -> `IIT Bombay`), city, skills, and interests into an editable panel.
2. **Startups / People** — Searches, filters and sorts **30 Indian startups with 39 linked founder records** using public source links, official domains, industry, location and stage. Ranking uses deterministic overlap weights plus a startup rubric score.
3. **Profile** — Displays founder background, startup description, public source links, shared points, email status, and real MX / catch-all domain signals from `email_check.py`.
4. **Email** — Generates a short draft from stored facts, labels founder email as **Not Available** unless legitimately sourced, and sends test mail only through the backend SMTP endpoint to `REACHOUT_TEST_RECIPIENT`.
5. **Tracker** — Tracks `Draft`, `Ready for Test`, `Test Sent`, `Sent`, `Failed`, and `Follow-up` with timestamps, +5 day follow-up dates, editable notes, and formula-safe CSV export. `Sent` is provider-confirmation-only.

## Setup

The static UI needs no API keys. PDF/DOCX parsing and SMTP test delivery use the optional Python backend and environment variables.

### Deployment API

The repository contains the deployed API under `api/`:

- `api/parse_resume.py` — `POST /api/parse-resume`
- `api/email_config.py` — `GET /api/email-config`
- `api/test_email.py` — `POST /api/test-email`
- `lib/reachout_backend.py` — shared request handling and parsing logic

Vercel uses `vercel.json` to build these Python functions alongside the static `index.html` frontend. If the API is unavailable, PDF/DOCX parsing falls back to browser-based parsing; SMTP falls back to a personal `mailto:` draft.

1. Clone this repository
2. Install backend dependencies: `python -m pip install -r requirements.txt`
3. Start the backend (default port 8000): `python lib/reachout_backend.py`.
4. In a second terminal, serve the frontend on a different port: `python -m http.server 5500`, then open `http://localhost:5500/`.
5. Enter your background or upload a PDF/DOCX/TXT resume, review the extracted fields, rank founders, inspect a profile, and test-send only to yourself. PDF/DOCX files are parsed in the browser when the API is unavailable; set `REACHOUT_ALLOWED_ORIGIN` before starting `lib/reachout_backend.py` when using the backend.

### Static hosting (discovery only)

1. Create a new **public** repository on GitHub (leave it empty).
2. From this folder: `git remote add origin https://github.com/<you>/<repo>.git` then `git push -u origin main`.
3. Repo → **Settings → Pages** → Source: *Deploy from a branch* → Branch `main`, folder `/ (root)` → **Save**.
4. The app goes live at `https://<you>.github.io/<repo>/`. GitHub Pages cannot run `lib/reachout_backend.py`; browser parsing works, while SMTP test sending requires a separate backend host.

### Safe SMTP test mode

Run the backend locally with Python 3.9+:

```powershell
$env:REACHOUT_SMTP_HOST="smtp.gmail.com"
$env:REACHOUT_SMTP_PORT="587"
$env:REACHOUT_SMTP_USER="your-account@example.com"
$env:REACHOUT_SMTP_PASSWORD="your-app-password"
$env:REACHOUT_SMTP_FROM="your-account@example.com"
$env:REACHOUT_TEST_RECIPIENT="your-account@example.com"
python lib/reachout_backend.py
```

Use an app password/provider token, never a normal account password. Credentials stay server-side. The endpoint rejects every recipient other than the configured test recipient and never sends to founder records.

Set `REACHOUT_API` in the frontend deployment configuration when the backend is hosted separately. It must point to the backend origin, and `REACHOUT_ALLOWED_ORIGIN` must match the frontend origin.

## Files

- `index.html` — Single-file discovery, ranking, drafting and tracker web application
- `lib/reachout_backend.py` — Test-only SMTP backend; environment variables are required
- `resume_extract.py` — Bounded PDF/DOCX/TXT extraction with MIME, extension, size, corruption, and empty-file checks
- `resume_parser.py` — Rule-based structured extraction for personal details, education, experience, skills, and interests
- `requirements.txt` — PyMuPDF and python-docx backend dependencies
- `email_check.py` — Python stdlib script for DNS MX lookup and SMTP `RCPT TO` catch-all probing on port 25 (tries up to 3 MX hosts per domain with retries)
- `email_check_output.txt` — Real recorded UTF-8 output from running `email_check.py` across all 30 domains (`2026-12-06 15:19:40`)
- `email_check_results.json` — Machine-readable JSON output from the same run
- `SOURCE_CHECK.csv` — Verification checklist (39 rows; **17 checked**, 22 still public-source only), with the quoted evidence for each checked row
- `tools/make_source_checklist.py` — Generates `SOURCE_CHECK.csv` from `index.html`
- `tools/apply_source_check.py` — Marks a founder as source-checked only when all three `SOURCE_CHECK.csv` review columns are `Y`
- `tests/smoke.test.js` — 13 automated app/dataset checks using `jsdom`
- `tests/test_email_check.py` — 7 mocked Python unit tests for `email_check.py`
- `package.json` — Test script configuration (`npm test`)
- `METHODOLOGY_GOOGLE_DOC.md` — Repository methodology document (Google-Docs-ready source; Google Drive integration is unavailable in this workspace)
- `Tally_Answers.md` — Local template for submission answers (gitignored so personal info is not pushed)

## Email Domain Check (Real Sample)

**Recorded run (`2026-12-06 15:19:40`, 30 domains in `email_check_output.txt`):**
- **30 / 30** domains returned MX records (including `groww.in`, which returned no MX in an earlier run; DNS results vary between runs)
- **15 / 30** are catch-all (accepted a random non-existent address with SMTP `250`)
- **15 / 30** rejected the fake address with SMTP `550` (domain signal only, not proof of individual mailboxes)
- **0 / 30** blocked/timed out across all tried MX hosts
- **0** individual founder mailboxes were probed or emailed; founder email records remain `Not Available` unless legitimately sourced

## Verify It Yourself

```bash
npm install            # only needed for the browser-less smoke tests (jsdom)
npm test                # 13 JavaScript checks + 14 Python tests = 27 tests
python -m unittest tests.test_resume tests.test_server -v  # upload API, PDF/DOCX/TXT extraction, and parser tests
python tools/make_source_checklist.py   # regenerate SOURCE_CHECK.csv from index.html
python tools/apply_source_check.py      # flags the checked (all-Y) founders; re-run after you verify more
python email_check.py --out email_check_output.txt --json email_check_results.json   # re-run the domain check (UTF-8 output)
```

`email_check.py` tries up to 3 MX hosts per domain and retries on timeout, so a single timeout is less likely to show as "blocked". Results can still vary between runs and networks.

## Source Verification Status (2026-12-06)

The original manually source-checked founder rows (now 17/39) retain the `source-checked` badge. Expanded records are labelled `public source` unless independently checked; a URL is provenance, not identity or mailbox verification.

- **Checked (17):** Harshil Mathur, Shashank Kumar, Vidit Aatrey, Sanjeev Barnwal, Lalit Keshre, Ritesh Arora, Aadit Palicha, Kaivalya Vohra, Nithin Kamath, Falguni Nayar, Amod Malviya, Tushar Vashisht, Bhavish Aggarwal, Kunal Shah, Deepinder Goyal, Sridhar Vembu, Archit Gupta.
- **Evidence:** every checked row in `SOURCE_CHECK.csv` quotes the matching text and records the date. Two founders (Deepinder Goyal, Amod Malviya) needed a second page for the college fact; both URLs are in the note.
- **Corrections made during checking:** Shashank Kumar's role changed from `CTO` to `Co-founder` (YC says "MD & Co-Founder") and Kaivalya Vohra's from `CTO` to `Co-founder` (Wikipedia lists Nikhil Mittal as CTO).
- **Not claimed:** I did not verify the remaining 22, so their profiles stay labelled **public source**.

## Honest Limitations

- Curated dataset of 30 startups and linked founders. Source confidence is shown per founder; public-source records are not presented as independently verified.
- No mailbox-level SMTP verification or email sending to founders; founder emails are not guessed.
- Heuristic fact-checker catches capitalized unknown words and unverified numbers, not lowercase hallucinations.
- `pdf.js` and `mammoth` are loaded from a public CDN for in-browser PDF/DOCX text extraction; embeddings (`all-MiniLM-L6-v2`) and local/in-browser LLM polishing are intentionally omitted in this static build to ensure zero-key reliability and are documented in `METHODOLOGY_GOOGLE_DOC.md`.

## Tech Stack

Static HTML, CSS, vanilla JavaScript (`localStorage`), and Python 3 standard library (`subprocess`, `smtplib`, `socket`, `argparse`, `json`) for domain signal verification.
