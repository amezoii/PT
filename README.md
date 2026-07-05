# Pentest Report Normalizer

Upload a penetration test report and get it back in plain English — a readable
web view and a downloadable PDF "readout" that a non-technical person can
actually understand.

It uses the Claude API to translate technical findings into everyday language
(what each issue means, why it matters, an analogy, and how to fix it), and
Playwright to render the result as a polished PDF.

## Features

- **Login / registration** — email + password, bcrypt-hashed, per-user reports.
- **Upload** — accepts PDF, DOCX, TXT, Markdown, XML / `.nessus` (Nessus, Burp),
  and JSON scanner exports. Max 25 MB.
- **Plain-English translation** — findings are rewritten by Claude into a
  structured, jargon-free format with severity, impact, analogies, fixes, a
  glossary, and prioritized next steps.
- **PDF readout** — a styled report generated with Playwright/Chromium, plus an
  on-screen HTML view.

## How it works

```
upload → extract text (PDF/DOCX/XML/JSON/…) → Claude (structured JSON) → Playwright PDF
```

Reports are processed in the background; the dashboard auto-refreshes and shows
a status (pending → processing → done / error) with view + download links.

## Setup

```bash
npm install
cp .env.example .env      # then edit .env and add your ANTHROPIC_API_KEY
npm start                 # http://localhost:3000
```

On first run, install the Playwright browser if you don't already have one:

```bash
npx playwright install chromium
```

(If your host ships a Chromium binary at a fixed path, set
`PLAYWRIGHT_CHROMIUM_EXECUTABLE` in `.env` instead — see `.env.example`.)

## Configuration

| Variable | Purpose | Default |
|---|---|---|
| `ANTHROPIC_API_KEY` | Anthropic API key (required for translation) | — |
| `NORMALIZER_MODEL` | Model used to rewrite findings | `claude-opus-4-8` |
| `SESSION_SECRET` | Cookie signing secret | dev fallback |
| `PORT` | Web server port | `3000` |
| `PLAYWRIGHT_CHROMIUM_EXECUTABLE` | Override Chromium path | unset |

## Project layout

```
server.js            Express app + session store
src/db.js            SQLite schema (users, reports)
src/auth.js          Registration, login, requireAuth middleware
src/parse.js         Extract text from PDF/DOCX/XML/JSON/text
src/normalize.js     Claude API call -> structured plain-English JSON
src/report.js        Build readout HTML + render PDF with Playwright
src/routes.js        Routes + background processing pipeline
views/               EJS templates (login, register, dashboard)
public/style.css     Styling
data/                SQLite DB, uploads, generated PDFs (gitignored)
```

## Notes

- Uploaded files and generated PDFs live under `data/` (gitignored).
- Data never leaves your server except the extracted report text sent to the
  Anthropic API for translation.
- The readout is an automated translation — verify against the original report
  before acting on it.
