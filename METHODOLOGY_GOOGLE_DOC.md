# Reachout — Methodology Document

## Approach

This tool is built around two constraints: **end-to-end reliability with zero paid APIs** and **fact-grounded personalization**. The discovery and matching UI remains a static `index.html` application using browser `localStorage`; an optional small Python backend handles PDF/DOCX parsing and test-only SMTP delivery without exposing credentials.

The workflow mirrors five clear steps:
1. **Background ingestion:** The user pastes CV text, uploads a PDF/DOCX/TXT resume, or loads a sample CV. The backend extractor and rule-based parser pull available personal, education, employment/internship, project, skill, and interest fields into editable review controls so the user controls every fact entering the matcher.
2. **Founder ranking:** Linked founders across 30 Indian startups are scored deterministically against the user's profile and ranked with explicit "why relevant" chips.
3. **Profile inspection:** Displays the startup summary, founder background, exact public source links, shared points, email status, and real domain-level MX/catch-all signals.
4. **Fact-constrained drafting:** Generates concise drafts from stored shared facts, validates drafts with a heuristic proper-noun/number checker, and routes test sending through the backend safety lock.
5. **Outreach tracking:** Tracks statuses (`Draft`, `Test Sent`, `Sent`, `Failed`, `Follow-up`), timestamps, notes, and CSV export.

---

## Data sourcing

I curated **30 Indian startups with linked founder records** from public, Terms-of-Service-safe pages and official company/founder pages:
- **Public encyclopedic & accelerator directories:** Wikipedia company/founder pages and the public Y Combinator company directory (`ycombinator.com/companies/...`).
- **Company & founder pages:** Official company About/Team pages (`acr.iitbombay.org` alumni profile, `innovaccer.com/about`, `chargebee.com/company/`, `smallcase.com/about/`, `sprinto.com/about-us/`), founder personal sites (`amodm.com`), and alumni pages (SASTRA alumni network).

No LinkedIn scraping, Crunchbase, or gated databases were used. Every startup and founder entry stores an explicit public `source` URL. Source-checked records are labelled separately from public-source records; public roles and affiliations can be out of date and must be reviewed before production use.

I opened the cited page for each founder and confirmed the college and role myself for 17 of the 39 founders (labelled 'source-checked' in the app, with the evidence in SOURCE_CHECK.csv). The other 22 are labelled 'public source': the page names the founder, but I did not find their college or exact title on it.

### "Startups I'd want to work at" rubric (scored 0–10)
Each startup was evaluated on five criteria (0–2 points each):
1. **Stage & durability (0–2):** Bootstrapped profitability, public maturity, or strong institutional backing.
2. **Product & traction (0–2):** Clear product-market fit and everyday developer or consumer adoption.
3. **Engineering culture (0–2):** Public engineering blogs, open-source contributions, or deep systems/AI challenges.
4. **Founder track record (0–2):** Technical depth or repeat execution.
5. **Early-career & intern learning value (0–2):** High ownership, fast-shipping teams, or strong mentorship density.

All 30 curated startups scored **7–9 / 10**, with a concise one-line rationale stored per startup.

---

## Email-finding method

To respect the rule against contacting real founders while still demonstrating real technical verification, I separated **pattern generation** from **domain-level verification**:

1. **Pattern generation:** From each founder's name and company domain, the UI displays three standard patterns (`first@domain`, `first.last@domain`, `flast@domain`), explicitly tagged `unverified`.
2. **Domain MX & Catch-All Script (`email_check.py`):** Using Python's standard library (`nslookup` + `smtplib` on port 25), the script checks each domain's MX records and sends an SMTP `RCPT TO` probe for a deliberately non-existent address (`this-address-should-not-exist-12345@domain`) without sending any email.

### Real sample results (`2026-12-06 15:19:40`, `email_check_output.txt`)
- **30 / 30 domains** returned MX records (including `groww.in`, which returned no MX in an earlier run, showing how DNS/`nslookup` and SMTP behavior vary across runs).
- **15 / 30 domains** (`browserstack.com`, `postman.com`, `nykaa.com`, `druva.com`, `freshworks.com`, `healthifyme.com`, `olaelectric.com`, `gupshup.io`, `zomato.com`, `swiggy.com`, `atherenergy.com`, `khatabook.com`, `clear.in`, `urbancompany.com`, `sprinto.com`) returned **250 Accepted (catch-all)** for the fake address — meaning mailbox-level SMTP checks cannot distinguish real addresses on these domains.
- **15 / 30 domains** (`razorpay.com`, `meesho.com`, `groww.in`, `zeptonow.com`, `zerodha.com`, `sharechat.com`, `udaan.com`, `innovaccer.com`, `chargebee.com`, `unacademy.com`, `cred.club`, `phonepe.com`, `sarvam.ai`, `smallcase.com`, `zoho.com`) returned **550 Rejected (not catch-all)**.
- **0 / 30 domains** were blocked across all tried MX hosts (`MAX_MX=3`, `RETRIES=2`).
- **0 founder mailboxes** were probed or emailed.

**Important caveats:**
- A `550` response on a fake address is a useful **signal**, not proof: some servers reject based on `MAIL FROM:<test@example.com>` policy or sender IP reputation, and `email_check.py` tries only up to 3 MX hosts (`MAX_MX=3`) with limited retries.
- Catch-all domains require alternative signals (published addresses on press/blog/GitHub pages) rather than SMTP guessing.

---

## Matching and personalisation

Ranking uses a transparent, deterministic weighted score so every match is explainable:
- **Base quality:** `startup.sc * 2` (14–18 points)
- **Shared college (+40, exact):** Highest signal, normalized via an alias dictionary (`ALIAS` map + `normCol`, so `IITB` matches `IIT Bombay`, `IITD` matches `IIT Delhi`, `UPenn` matches `University of Pennsylvania`, `BITS` matches `BITS Pilani`).
- **Shared city (+15, exact):** Normalizes common city variants (`Bangalore` -> `Bengaluru`, `Gurgaon` -> `Gurugram`).
- **Skill overlap (+8 per matching tag, capped at +24, exact):** Compares user skills against startup `tags[]`.
- **Interest overlap (+6 per match, estimated):** Substring match against startup description, sector, and tags.
- **Fallback:** If nothing overlaps, the founder is still ranked by startup rubric score and labeled honestly as a fallback match.

### Personalisation & Hallucination Guard
Drafts are assembled strictly from stored facts in `st.p` and the selected startup/founder object across selectable angles (Auto, Shared college/city, Product & skills). Before sending, `checkDraft()` scans the subject and body for capitalized proper nouns and numbers (allowing `15` for the 15-minute chat ask) that do not appear in the allowed fact set from both profiles, flagging any potential unverified claims for manual review.

---

## Tools and AI used

- **AI Coding Assistants:** Gemini 4 (Antigravity) for the initial single-file app scaffold, compiling the startup/founder dataset, and a QA/security/performance audit pass; OpenCode for independent verification of the dataset, founder source URLs, the automated tests, and the documentation. All AI output was reviewed, corrected, and re-tested locally; the shipped app contains no model calls at runtime.
- **Runtime AI / Paid APIs:** **None.** The live web app uses zero external LLM APIs, zero embeddings servers, and zero paid services. PDF/DOCX parsing runs in the browser with PDF.js/Mammoth (loaded from a public CDN) and can use the optional `lib/reachout_backend.py` API; SMTP test delivery uses the backend or a `mailto:` fallback.

---

## Tech stack and architecture

- **Frontend:** Single-file static web application (`index.html`) using semantic HTML, CSS custom properties (with automatic dark mode), and vanilla JavaScript.
- **Persistence:** Browser `localStorage` (`rch_v2` key) — no database. CV text and browser-parsed PDF/DOCX content stay in the browser; when the optional backend is used, the upload is parsed and not stored.
- **Verification Script:** Python 3 standard library (`subprocess`, `smtplib`, `socket`, `datetime`) in `email_check.py`.
- **Hosting:** The UI is a single static `index.html`; the optional `lib/reachout_backend.py` provides resume parsing and SMTP test sending. Browser PDF/DOCX parsing works on static hosting, while SMTP requires a backend or `mailto:` fallback.
- **Safety Architecture:** Test sending uses `lib/reachout_backend.py`; the backend allows only `REACHOUT_TEST_RECIPIENT` and never accepts a founder address.

---

## Costs

- **Current build & hosting cost:** **$0** (static file or free GitHub Pages + Python stdlib script run locally).
- **Estimated cost to verify 1,000 founders (extrapolated):** **~$1–3 per 1,000 founders** (estimate).
  - *Assumptions:* Open-source SMTP verification software (e.g., self-hosted Reacher) is free. Testing 5–8 email patterns per non-catch-all founder across 1,000 founders requires ~5,000–8,000 throttled SMTP probes, which takes a few hours on a basic ~$5/month VPS with outbound port 25 open (a small fraction of one month's compute, plus ~$0 for DNS MX lookups). Port 25 must be permitted by the hosting provider; many cloud providers block it by default, in which case a paid verifier at roughly $30–100 per 1,000 lookups is the practical alternative.
  - *Comparison:* Commercial enrichment/verification APIs (e.g., Hunter, Apollo, ZeroBounce) typically cost $30–100+ per 1,000 verified lookups. Self-hosted MX + catch-all filtering before probing drops probe volume by ~40–50% (since catch-all domains can be skipped immediately).

- **Backend deployment:** The test-email backend uses only Python standard library components for HTTP/SMTP plus PyMuPDF and python-docx for resume parsing. SMTP host, port, username, app password/token, sender, and the user's own test recipient are supplied as environment variables. Estimated discovery/verification cost for 1,000 founders is $0 for DNS MX checks plus approximately $1–3 of low-cost self-hosted compute for throttled domain-level checks; this is an estimate and not mailbox proof. Paid enrichment APIs are optional and not required.

---

## Limitations and trade-offs

1. **Curated dataset & partial verification (30 startups, 39 linked founder records):** Records use public source links and official company domains. Founder fields remain public-source or source-checked as labelled; absence of a checked badge is not a claim of verification. Scaling requires the same manual verification workflow (`SOURCE_CHECK.csv` + `tools/apply_source_check.py`).
2. **Rule-based resume parsing:** PDF, DOCX, and TXT extraction is available through the optional Python backend using PyMuPDF and python-docx. Scanned PDFs without a text layer are rejected with a manual-upload message; semantic embeddings remain out of scope.
3. **No mailbox-level SMTP verification:** `email_check.py` stops at domain MX + fake-address catch-all probing. Individual founder emails are never probed or verified. The app stores founder email as `Not Available` unless legitimately sourced.
4. **Heuristic validator:** `checkDraft()` flags unexpected capitalized words and numbers, which means it can miss lowercase unsupported claims or flag legitimate capitalized sentence-starter words outside its common-word allowlist.
5. **Test-only outreach tracking:** `lib/reachout_backend.py` sends only to `REACHOUT_TEST_RECIPIENT`; successful provider confirmation is recorded as `Test Sent`, failures as `Failed`, and drafts as `Draft`. Real founder sending is intentionally not implemented.

---

## Beyond the product

If taking this from an assignment demo to a production founder-outreach product:
1. **Semantic matching polish:** Add optional local/WebGPU semantic similarity when keyword overlap is sparse, only after privacy, performance, and fact-grounding validation.
2. **Reply-rate feedback loop:** Track which shared hooks (alumni vs. skill overlap vs. project) earn replies and adjust ranking weights dynamically using simple multi-armed bandit / logistic weighting.
3. **Warm-intro path discovery:** Surface second-degree connections (e.g., shared college clubs, alumni networks, open-source repo contributors, or mutual mentors) before resorting to cold email.
4. **Deliverability & follow-up sequencing:** Add automated SPF/DKIM/DMARC domain health checks, per-inbox daily send caps, jittered sending windows, and automated +5/+10 day follow-up bumps that cancel immediately when an IMAP/Gmail API reply is detected.
5. **Privacy & DPDP compliance:** Store founder records with explicit public provenance URLs, honour opt-out/deletion requests, keep candidate resume PII strictly client-side or encrypted with minimal retention, and enforce one-click unsubscribe headers on any real outreach.
