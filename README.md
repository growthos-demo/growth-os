# Growth OS

A local web app that audits a business website and turns the result into a 30-day growth plan — with a working "agency office" screen that shows five specialist agents running the audit end to end.

Built with FastAPI, SQLite and plain server-rendered HTML. No build step, no cloud services, no API keys. Run one file and it opens in your browser.

![Agency office](docs/screenshots/office.png)

---

## What it does

1. **Reads a real website.** Fetches the page, follows redirects, parses the HTML, and pulls structured data (title, meta description, headings, schema.org JSON-LD, Open Graph, contact links, WhatsApp links, forms, page weight, HTTPS, robots and sitemap).
2. **Runs 23 checks** across four axes — visibility, trust, conversion, content. Every check returns a status (`pass` / `warn` / `fail` / `unknown`), the evidence it was based on, a confidence level and a fix.
3. **Scores the business** with weighted axis scores and an overall percentage.
4. **Builds a 30-day plan** from the failed and weak checks: opportunities ranked by impact, then tasks with time budgets, ordered week by week.
5. **Exports a PDF report** in Arabic, right-to-left, with embedded fonts.
6. **Shows the work happening** on the office screen: five agents, a live pipeline, a task board and an approvals board.

### The one rule behind the numbers

No number appears without a source. A value is either measured by the audit (and shown with the evidence it came from), or entered by the user with a source attached. Anything that could not be verified is labeled **غير متحقق** (unverified) or **تقديري** (estimated) instead of being filled in with a plausible-looking guess. Checks that cannot be evaluated return `unknown` and explain why.

---

## Screenshots

| Landing (Arabic, RTL) | Landing (English) |
| --- | --- |
| ![Arabic landing](docs/screenshots/landing-ar.png) | ![English landing](docs/screenshots/landing-en.png) |

| Agency office | Audit report |
| --- | --- |
| ![Office](docs/screenshots/office.png) | ![Report](docs/screenshots/report.png) |

---

## Quick start

**Requirements:** Python 3.10 or newer, and an internet connection while an audit runs (the audit fetches the site it is checking).

### Windows

1. Unzip the folder somewhere stable, for example `C:\GrowthOS`.
2. Double-click `START-Windows.bat`.
   It creates a virtual environment, installs the dependencies and starts the server.
3. The browser opens at `http://127.0.0.1:8000`. If port 8000 is busy, the launcher picks the next free port and prints it.

### macOS / Linux

```bash
cd growth-os
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

`run.py` creates the database if it is missing, loads the demo business, starts the server and opens the browser. Stop it with `Ctrl+C`.

### Pages

| Route | What it is |
| --- | --- |
| `/` | Landing page. `?lang=en` switches to English; Arabic is the default. |
| `/office` | Agency office screen: agents, pipeline, task board, approvals. |
| `/app` | Business dashboard: list of businesses, last audit, task progress. |
| `/business/new` | Add a business and its competitors. |
| `/business/{id}` | One business: audit button, latest result, metrics. |
| `/business/{id}/report` | Full audit report. |
| `/business/{id}/report.pdf` | The same report as a PDF. |
| `/business/{id}/plan` | 30-day plan with task toggles. |
| `/business/{id}/competitors` | Competitor list and comparison. |
| `/health` | Health check, returns `{"status": "ok"}`. |

The demo business (a dental clinic in Alexandria, with three competitors and sourced metrics) is seeded on first run so every screen has real content. Delete `data/growthos.db` to start empty.

---

## The office screen

The office screen is the product's front end, not a mockup. Pressing **ابدأ التحليل** runs the same engine the dashboard uses, against the same database, and streams progress stage by stage.

**Five agents**

| Agent | Job | Stage |
| --- | --- | --- |
| الباحث — Researcher | Fetches the site and competitor pages, collects public data | `site`, `competitors` |
| المحلل — Analyst | Evaluates the 23 checks and turns signals into scores and evidence | `checks` |
| الاستراتيجي — Strategist | Ranks opportunities and builds the 30-day plan with time budgets | `plan` |
| الكاتب — Writer | Turns findings into report copy and the WhatsApp follow-up draft | `writer` |
| المصمم — Designer | Lays out the report and the PDF | `done` |

Progress is exposed at `GET /api/office/state`, which the page polls while a run is active. The pipeline is driven by real stage transitions from `app/office.py`, not by a timer.

**Boards**

- **الفريق (Team):** each agent with its live status — idle, working, done.
- **المهام (Tasks):** the generated plan tasks, toggleable.
- **الموافقات (Approvals):** actions the audit recommends but will not perform on its own (publishing changes, contacting customers). Each one is a card with the exact text that would go out, approve or reject. Approving records the decision; nothing is sent anywhere.
- **التقرير (Report):** the summary of the last run with a link to the full report.

All graphics are drawn with CSS, SVG and canvas in the page. There are no stock images, no icon fonts and no placeholder boxes.

---

## How the engine works

```
website.fetch()      →  page signals (HTML, headers, JSON-LD, links, weight)
checks.run()         →  23 results: status, evidence, confidence, fix, weight
plan.build_*()       →  opportunities ranked by impact → 30-day tasks
engine.run_audit()   →  axis scores, overall score, audit row, tasks, approvals
pdf.build_pdf()      →  Arabic RTL PDF with embedded fonts
```

**Scoring.** Each check carries a weight from 1 (light) to 5 (critical). An axis score is the weighted share of passing checks, with `warn` counting partially and `unknown` excluded rather than counted as a failure. The overall score is the weighted average of the four axes. The four axes and their weights live in `app/audit/checks.py`.

**Unknown is a real result.** If the page cannot be fetched, or a signal is genuinely absent, the check returns `unknown` with the reason. It is not silently scored as zero, and it does not inflate the score either.

**Plan generation.** Failed checks become opportunities sorted by severity times weight. The top opportunities are expanded into concrete tasks with an estimated time cost, spread over four weeks, capped so the plan fits the stated budget. The plan is stored, so tasks survive restarts and can be checked off over the following weeks.

**PDF.** ReportLab with IBM Plex Sans Arabic, shaped with `arabic-reshaper` and `python-bidi`. Fonts are bundled in `app/data/fonts/`, so the PDF renders the same on any machine without installing anything.

---

## Project structure

```
growth-os/
├── run.py                    launcher: init db, seed demo, pick a port, open browser
├── START-Windows.bat         Windows one-click launcher (creates .venv, installs, runs)
├── requirements.txt
├── app/
│   ├── main.py               FastAPI app and all routes
│   ├── content.py            landing page copy, Arabic and English
│   ├── office.py             agents, pipeline stages, run state, approvals
│   ├── seed.py               demo business, competitors, sourced metrics
│   ├── db.py                 SQLite schema and helpers
│   ├── audit/
│   │   ├── website.py        fetch and parse a page into signals
│   │   ├── checks.py         the 23 checks, axes and weights
│   │   ├── plan.py           opportunities, 30-day plan, weekly summary
│   │   ├── engine.py         orchestration, scoring, persistence, approvals
│   │   └── pdf.py            Arabic RTL PDF report
│   ├── templates/            Jinja2 templates
│   ├── static/               CSS, JS, bundled fonts
│   └── data/fonts/           fonts used by the PDF renderer
├── tools/
│   ├── preview.py            headless audit + PDF + screenshots (v1 engine)
│   └── preview_web.py        full app screenshots through the office run
└── data/                     created at runtime: growthos.db, reports/, shots/
```

`data/` is generated. It is not part of the repository (see `.gitignore`).

---

## Data model

SQLite, one file at `data/growthos.db`.

| Table | Holds |
| --- | --- |
| `businesses` | Name, website, city, category, contact details, notes |
| `competitors` | Competitor name, website, and the public rating/review data found for it |
| `metrics` | Numeric business facts (rating, review count, response time…) each with a source and a verification status |
| `audits` | One row per run: overall score, axis scores, findings, strengths, and the raw payload |
| `tasks` | Plan tasks: title, axis, impact, time estimate, week, done flag |
| `approvals` | Recommended actions awaiting a human decision, with the exact text |

Every metric row carries `source` and `status` (`مؤكد` / `غير متحقق` / `تقديري`), which is what keeps the "no number without a source" rule enforceable in the UI.

---

## Configuration

There is nothing to configure to run it. A few things can be changed:

- **Port:** `run.py` starts at 8000 and takes the first free port within 30.
- **Database:** `data/growthos.db`, created on first run.
- **Reports:** `data/reports/`, one PDF per export.
- **Audit target:** set per business in the dashboard, or through `/business/new`.

---

## Limitations

- **Local single user.** No accounts, no authentication, no multi-tenant isolation. It binds to `127.0.0.1` and is meant to run on one machine.
- **An audit needs the site to be reachable.** If the page cannot be fetched, most checks return `unknown` and the report says so. It does not fall back to invented data.
- **Public signals only.** The audit reads what the page serves to a normal HTTP client. It does not run JavaScript, so client-side-rendered content is not seen, and it does not query Google rankings, Search Console, or any paid data source.
- **Competitor ratings come from public listings** and are shown with their source. Where sources disagree, both are kept rather than averaged.
- **Approvals do not send anything.** Approving a card records a decision in the database. Publishing, emailing or messaging a customer is left to the operator.

---

## Third-party assets

- **IBM Plex Sans Arabic** — SIL Open Font License 1.1. Bundled in `app/static/fonts/` and `app/data/fonts/` so the interface and the PDF render identically offline. See `app/data/fonts/OFL.txt` if you redistribute the fonts.
- Python packages listed in `requirements.txt`, each under its own license.
