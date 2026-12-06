# Reachout – Project Methodology

**Project:** Reachout cold-emailing platform for Indian startup founders  
**Repository:** [GitHub repository](https://github.com/Prasad9476/cold-emailing_tool)  
**Deployed application:** [cold-emailingtool.vercel.app](https://cold-emailingtool.vercel.app)  
**Document status:** Google-Docs-ready source; no connected Google Docs session was available.

## Table of contents

1. [Approach](#approach)
2. [Data sourcing](#data-sourcing)
3. [Email-finding method](#email-finding-method)
4. [Matching and personalisation](#matching-and-personalisation)
5. [Tools and AI used](#tools-and-ai-used)
6. [Tech stack and architecture](#tech-stack-and-architecture)
7. [Costs](#costs)
8. [Limitations and trade-offs](#limitations-and-trade-offs)
9. [Beyond the product](#beyond-the-product)

## Approach

Reachout is an explainable outreach-assistance tool, not an automated mass-mailing system. It prioritises fact-grounded recommendations, public provenance, local persistence, and a hard safety boundary around email testing.

The workflow is:

1. The user enters or pastes background information, or uploads a PDF, DOCX, or TXT resume. The optional Python backend validates the extension/MIME, size, file signature, corruption, and selectable text, then applies rule-based extraction for personal details, education, work/internship history, projects, skills, and interests. Extracted values remain editable.
2. The user searches startups or browses linked founders. The recommendation engine scores each founder using the selected startup record and the user's profile.
3. The profile view shows role, associated startup, public source links, confidence label, startup details, relevance reasons, and email-status explanation.
4. The email screen generates a short draft from stored facts. A heuristic checker flags unexpected capitalised terms and numbers for review.
5. Drafts and test attempts are recorded in the outreach tracker. A test send is allowed only through the backend and only to the configured test recipient.

The application does not send outreach to founders. A successful provider response is recorded as `Test Sent`; an SMTP or configuration failure is recorded as `Failed`.

## Data sourcing

The current catalogue contains **50 Indian startup records and 59 linked founder records**. Each startup includes a name, domain, description, industry, city, stage label, tags, public source URL, and rubric score. Founder records include name, role, associated startup, education field where available, source URL, source-confidence label, and email-status metadata.

The catalogue is embedded in `index.html`. User profile data, structured resume review data, drafts, selections, and outreach records persist in browser `localStorage` under `rch_v2`.

### Source policy

- Records use public company pages, founder pages, alumni pages, Wikipedia pages, and the public Y Combinator directory where cited.
- Every record includes an explicit public source URL. A source URL is provenance; it is not by itself proof that every field is current.
- The original manually checked founder subset is marked `source-checked`. Expanded records remain `public source` unless independently checked.
- No LinkedIn scraping, gated databases, or private contact lists are used.
- Founder emails are not guessed. The current dataset marks founder email as `Not Available` unless a legitimate public business email is added later with a source.

### Startup discovery and duplicate handling

The Startups screen supports search across name, domain, industry, city, stage, and description. It supports industry filtering and sorting by name, rubric score, or stage. Founder recommendations iterate over the same startup records, so recommendations cannot refer to a separate synthetic company list.

Startup IDs are checked for uniqueness by the automated smoke test. Founder relationships are represented within startup records, allowing multiple founders per startup and a founder to appear in more than one associated company record when supported by the source data.

## Email-finding method

The implementation separates public-contact discovery from domain-level mail infrastructure checks.

### Founder email records

The application does not construct or display guessed founder addresses.

| Status | Meaning |
|---|---|
| `Verified` | A legitimate current public business address is confirmed through an allowed source or service. |
| `Unverified` | A public lead exists but has not been sufficiently verified. |
| `Invalid` | Syntax or an allowed verification check indicates the address should not be used. |
| `Catch-all` | The domain accepts arbitrary recipients; an individual mailbox cannot be confirmed. |
| `Not Available` | No legitimate founder address is stored; this is the current default. |

The UI currently displays founder email as `Not Available`. It does not claim that an MX record confirms an individual mailbox.

### Domain checks

`email_check.py` uses Python's standard library and `nslookup` to find MX records. It can issue an SMTP `RCPT TO` probe for a deliberately non-existent address to classify a domain as catch-all, rejected, blocked, inconclusive, or no-MX. The probe does not send an email and does not test a founder's address.

The recorded sample checked 30 domains: 30 returned MX records, 15 accepted the fake address as catch-all, 15 rejected it, and none was blocked in that run. These are domain-level signals only. A rejection is not proof that a particular mailbox exists, and catch-all acceptance prevents mailbox confirmation.

### Test email workflow

The browser sends a test request to `server.py` with the edited subject and body. The backend reads SMTP credentials only from environment variables, compares the requested recipient with `REACHOUT_TEST_RECIPIENT`, and rejects every other recipient. It records test-attempt metadata without storing the SMTP password. No founder record can be used as the recipient. Tracker states are `Draft`, `Ready for Test`, `Test Sent`, `Sent`, `Failed`, and `Follow-up`; `Sent` is not selectable for a new record because only provider confirmation may create it.

## Matching and personalisation

Ranking is deterministic and explainable. Every result contains reasons rather than an opaque model score.

| Signal | Weight / behaviour |
|---|---|
| Startup rubric | `startup.sc * 2` base score |
| Shared college | +40 for an exact match after alias normalisation |
| Shared city | +15 for an exact normalised city match |
| Skill overlap | +8 per matching startup tag, capped at +24 |
| Interest overlap | +6 per matching interest in startup text, tags, or sector |
| No overlap | Keeps the rubric score and labels the result as fallback |

The matcher normalises aliases such as IIT abbreviations and Bangalore/Bengaluru or Gurgaon/Gurugram. The profile view shows the associated startup and exact relevance reasons.

Draft personalisation uses values already present in the user's profile and selected founder/startup record. `checkDraft()` flags unexpected capitalised words and numbers, but it is a review aid rather than a complete fact-checker.

## Tools and AI used

- The shipped runtime contains no LLM calls, embeddings service, or paid AI API.
- The application uses vanilla JavaScript for extraction, filtering, ranking, drafting, rendering, and local persistence.
- The domain-check utility uses Python standard-library modules, `nslookup`, `smtplib`, sockets, retries, and timestamps.
- AI coding assistants supported development, dataset compilation, review, and testing. Their output was reviewed; the live application does not depend on an AI service.
- Tests use Node.js with `jsdom` for browser smoke tests and Python `unittest` with mocks for the domain checker.

## Tech stack and architecture

| Layer | Implementation |
|---|---|
| Frontend | Static HTML/CSS/vanilla JavaScript in `index.html` |
| Startup/founder data | Curated JavaScript records with public source URLs and linked founder arrays |
| User persistence | Browser `localStorage`, key `rch_v2` |
| Domain verification | Python 3 standard-library script in `email_check.py` |
| Resume extraction | PyMuPDF, python-docx, and Python standard-library TXT decoding |
| Structured resume parsing | Rule-based `resume_parser.py` |
| Safe test email | Python standard-library SMTP backend in `server.py` |
| Test-attempt persistence | Ignored `test_email_attempts.json` metadata file on the backend host |
| Automated tests | `tests/smoke.test.js` and `tests/test_email_check.py` |
| Hosting | Static frontend on Vercel; backend requires a separate compatible host |

The frontend never receives SMTP credentials. Without backend environment variables, the UI reports unavailable/not configured and does not claim that an email was sent.

## Costs

The current application has no mandatory paid API or database cost. Static hosting can be free, and the domain checker uses Python's standard library. SMTP provider charges depend on the chosen provider; a personal test account or free provider may be sufficient for assignment testing, subject to provider terms.

### Estimate for 1,000 founders

| Cost item | Planning assumption |
|---|---|
| Public source review | $0 software cost; manual quality-control time remains required |
| DNS MX lookup | $0 using standard DNS tools, subject to ordinary network limits |
| Domain-level catch-all checks | Approximately $1–3 of low-cost self-hosted compute for throttled processing, as an estimate |
| Legitimate public-email discovery | $0 when manually reviewed from permitted public pages; paid services are optional |
| Mailbox verification | No guaranteed price; catch-all and anti-enumeration behaviour limit what SMTP can prove |
| Hosting | $0 for a static free tier; backend cost depends on the host and usage |

This estimate assumes rate-limited checks, no paid enrichment API, no LinkedIn scraping, and no bulk email delivery. Commercial services may cost more and are not required.

## Limitations and trade-offs

1. The dataset is curated rather than continuously synchronised. Public roles, stages, and affiliations can change.
2. Public links and source-checked labels do not guarantee that every field is current.
3. The current sample has no verified founder email records; all 59 linked founders are `Not Available` for email.
4. Resume parsing is rule-based. Empty, corrupted, unsupported, or scanned/no-text documents are rejected or left for manual entry; extraction must be reviewed before matching.
5. MX and fake-recipient SMTP responses are domain signals, not individual mailbox verification.
6. The heuristic draft checker can miss unsupported lowercase claims and flag legitimate capitalised words.
7. User data persists in browser `localStorage`; it is not a multi-user database or authenticated account system.
8. The backend is test-only. It does not implement real founder outreach, reply ingestion, unsubscribe handling, scheduling, or production queueing.
9. Google Docs publication could not be completed automatically because no connected Google Drive/Docs session was available.

## Beyond the product

The following are planned improvements, not current capabilities:

- Move the catalogue and tracker to an authenticated database with encrypted sensitive fields and audit history.
- Add source dates, field-level confidence, change detection, and opt-out/deletion handling.
- Add permitted public-contact ingestion and optional discovery integrations behind explicit consent and provider terms.
- Add a verification queue recording syntax, MX, catch-all results, timestamps, and provider responses without overstating mailbox certainty.
- Add PDF parsing and optional local/WebGPU semantic matching only after privacy and fact-grounding validation.
- Add reply tracking, follow-up scheduling, sending limits, unsubscribe support, and deliverability controls before real outreach.
- Deploy the frontend with a protected serverless or hosted backend using encrypted environment variables and credential-free logs.
