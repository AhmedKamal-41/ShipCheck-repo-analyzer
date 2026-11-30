<div align="center">
  <img src="docs/shipcheck-mark.svg" alt="ShipCheck repository and checkmark" width="112">
</div>

# ShipCheck - GitHub Repository Analyzer

Paste a public GitHub URL to see how easy the project is to run, test, and maintain. ShipCheck gives you a score out of 100, shows the files behind its findings, and suggests questions you can ask the author in a code review or interview.

Next.js frontend · FastAPI analysis service · GitHub REST API · PostgreSQL report storage.

![Next.js](https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-Python-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
[![CI](https://github.com/AhmedKamal-41/ShipCheck-repo-analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/AhmedKamal-41/ShipCheck-repo-analyzer/actions/workflows/ci.yml)

**[Try ShipCheck](https://mindful-quietude-production.up.railway.app/)** · **[Open a completed report](https://mindful-quietude-production.up.railway.app/reports/dcac8a17-cc36-4720-bd72-01f794b106bc)**

<p align="center">
  <a href="docs/screenshots/landing.png"><img src="docs/screenshots/landing.png" alt="ShipCheck landing page with the public octocat/Hello-World URL entered in the analysis form" width="100%"></a>
</p>

## Table of contents

- [Overview](#overview) · [Key features](#key-features) · [Screenshots](#screenshots)
- [Engineering highlights](#engineering-highlights) · [System architecture](#system-architecture) · [Repository analysis lifecycle](#repository-analysis-lifecycle)
- [How scoring works](#how-scoring-works) · [Technology stack](#technology-stack)
- [Testing strategy](#testing-strategy) · [API reference](#api-reference)
- [Local setup](#local-setup) · [Environment variables](#environment-variables) · [Deployment](#deployment)
- [Project structure](#project-structure) · [Known limitations](#known-limitations) · [Future improvements](#future-improvements) · [Author](#author)

## Overview

A README can tell you a project has tests. A reviewer still needs to find those tests, see how CI runs them, and decide what to ask next. ShipCheck reads the repository’s default branch and puts those signals in one shareable report.

For example, `octocat/Hello-World` scored **45/100**. Its README contains just `Hello World!`. The report flags the missing setup instructions, shows the text it found, and suggests adding a command a new contributor can run. The same report includes a question about how the author would test the critical paths. [Explore this report](https://mindful-quietude-production.up.railway.app/reports/dcac8a17-cc36-4720-bd72-01f794b106bc).

## Key features

| What you can do | What you see |
| --- | --- |
| Review a repository at a glance | An overall score and six category scores covering setup, testing, dependencies, maintainability, architecture, and docs. |
| Inspect a finding | Expand a check to see its result, the evidence available, and a suggested fix. Evidence can include paths, line ranges, and snippets. |
| Review the code structure | See how many routes were found, where Python code is complex, and which sampled modules import each other. |
| Prepare interview questions | Get up to ten questions chosen from repository signals such as the presence of tests, CI, or Docker. |
| Share a review | Open the saved report by URL. Other readers can inspect the same findings without running another analysis. |

## Engineering highlights

- **Source sampling.** The backend filters binaries, dependencies, build output, and minified files. It selects up to 250 source blobs within a 5 MiB content budget. Repository metadata and key-file reads are separate. [File filters and limits](backend/app/core/repo_limits.py) · [Candidate selection](backend/app/services/candidate_selector.py)
- **Language-aware analysis.** The analyzer discovers FastAPI routes from Python syntax, Next.js routes from file conventions, and Express routes from source patterns. It also checks Python complexity and counts explicit uses of TypeScript `any`. [Code analyzers](backend/app/analyzers/code)
- **Import graph.** NetworkX maps imports between sampled modules and finds cycles, frequently imported modules, and files without detected incoming imports. These are starting points for a reviewer to investigate. [Architecture analyzer](backend/app/analyzers/code/architecture.py)
- **Two report formats.** The browser uses structured recommendations with fields for `what`, `where`, `why`, and `how`. The API also serves the original text format for existing clients. [Report API](backend/app/api/reports.py)

## System architecture

```mermaid
flowchart TD
    UI["Next.js report viewer"] -->|"Analyze or read a report"| API["FastAPI"]
    API -->|"Read default branch and files"| GH["GitHub REST API"]
    API -->|"Pass repository evidence"| Analyzer["Static analyzers and scoring"]
    Analyzer -->|"Findings and interview questions"| API
    API -->|"Save and load reports"| DB[("PostgreSQL")]
```

## Repository analysis lifecycle

1. **Submit a URL.** The API validates the GitHub URL, checks the submission rate limit, and creates a pending report.
2. **Read the default branch.** ShipCheck requests repository metadata, the file tree, and key files. It then selects source files for deeper inspection.
3. **Analyze the evidence.** Rules inspect setup instructions, CI, tests, dependency files, and code. Where applicable, analyzers also discover routes and build an import graph.
4. **Score and explain.** The scoring rules combine the findings into six category scores. A separate rule set picks interview questions based on the stack and practices detected.
5. **Save and display.** The API saves the result in PostgreSQL and returns the report ID. The browser opens that report. A GitHub rate-limit failure is recorded so the user can see what happened and retry later.

## How scoring works

| Category | Weight | Examples of evidence |
| --- | ---: | --- |
| Runability | 20% | Install and run instructions, Docker setup |
| Testing & CI | 20% | Test directories, CI workflows |
| Security & Deps | 20% | Dependency pinning, possible secret patterns |
| Maintainability | 15% | Complexity, type safety, code smells |
| Architecture | 15% | Import cycles and heavily referenced modules |
| Documentation | 10% | README content and structure |

A pass earns 10 points, a warning earns 5, and a failure earns 0. Inside each category, ShipCheck weights checks by severity, confidence, and scope. It then combines the category scores using the percentages above. **A category with no applicable checks receives 100**, so open the findings to see how much evidence supports a score. [Scoring implementation](backend/app/services/analyzer.py)

## Technology stack

| Layer | Tools | Role |
| --- | --- | --- |
| Interface | Next.js 16, React 19, TypeScript, Tailwind CSS | Repository entry, score breakdown, expandable findings, interview pack |
| API and storage | FastAPI, SQLAlchemy, Alembic, PostgreSQL | Accept submissions, run analysis, persist and serve reports |
| Static analysis | Python AST, Radon, tree-sitter, NetworkX | Inspect source, measure Python complexity, and map imports |
| Quality assurance | pytest, Playwright, k6, GitHub Actions | Check the analyzer, API contracts, browser flows, and endpoint performance |

## Screenshots

These views come from the same completed analysis of `octocat/Hello-World`. Click any image for the full-size version.

### Report overview

The overall score is **45/100**. The category breakdown shows where to start reading, and each check opens to reveal its evidence.

<p align="center">
  <a href="docs/screenshots/report.png"><img src="docs/screenshots/report.png" alt="Completed octocat/Hello-World report showing an overall score of 45, six category scores, and the first checks" width="100%"></a>
</p>

### A finding and its evidence

The README exists, but a new contributor has no command to run. Expanding the warning shows the original text and the suggested fix.

<p align="center">
  <a href="docs/screenshots/finding.png"><img src="docs/screenshots/finding.png" alt="Expanded README finding with the Hello World! snippet, missing install and run instructions, and a suggested fix" width="100%"></a>
</p>

### Interview questions

The reviewer can turn a missing test suite or CI workflow into a concrete conversation about what the author would build first.

<p align="center">
  <a href="docs/screenshots/interview.png"><img src="docs/screenshots/interview.png" alt="Ten interview questions for octocat/Hello-World covering tests, setup, CI, and project maintenance" width="100%"></a>
</p>

## Testing strategy

| Layer | Coverage |
| --- | --- |
| [Backend tests](backend/tests) | Scoring, ingestion, GitHub error handling, and API behavior. The backend coverage threshold is 80%. |
| [API contracts](tests/contract) | Response shape for submissions, saved reports, and versioned recommendations. |
| [Browser tests](frontend/tests/e2e) | Playwright checks the user-facing flows in Chromium. |
| [Performance scripts](tests/performance) | k6 exercises the health and saved-report endpoints. |

Pushes and pull requests targeting `main` or `master` verify backend tests, frontend lint and build, Chromium tests, API contracts, and k6 performance tests. The k6 job starts a disposable local API and checks both its health endpoint and a saved report. [GitHub Actions](https://github.com/AhmedKamal-41/ShipCheck-repo-analyzer/actions/workflows/ci.yml)

With the dependencies from [Local setup](#local-setup) installed and the backend virtual environment active, run these from the repository root on macOS or Linux.

```bash
TESTING=1 make test-backend
(cd frontend && npx playwright install chromium && npm run test:e2e)
```

Use a migrated, disposable PostgreSQL database for `make test-contract`. The k6 report script takes a `BASE_URL` and an existing `REPORT_ID`. [Test plan](docs/qa/test-plan.md) · [Test matrix](docs/qa/test-matrix.md) · [Manual test cases](docs/qa/manual-test-cases.md) · [Bug report template](docs/qa/bug-report-template.md) · [Release checklist](docs/qa/release-checklist.md)

## API reference

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Check that the API is responding. |
| GET | `/db-check` | Check the database connection. |
| POST | `/api/analyze` | Submit `{"repo_url":"https://github.com/octocat/Hello-World"}` and receive a `report_id`. |
| GET | `/api/reports/{id}` | Read the saved report. The default `?v=1` returns text recommendations. Use `?v=2` for their structured fields. |
| GET | `/api/reports?limit=20` | List recent reports. |
| POST | `/api/fetch-repo` | Fetch repository metadata using `{"url":"https://github.com/octocat/Hello-World"}`. |

## Local setup

Install Docker with Compose, Python 3.12, and Node.js 22.13+ in the 22.x line. From the repository root, start PostgreSQL.

```bash
docker compose -f infra/docker-compose.yml up -d postgres
```

Start the API in one terminal.

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m alembic upgrade head
python -m uvicorn app.main:app --reload --port 8000
```

On Windows PowerShell, use `py -3.12 -m venv .venv` and `.\.venv\Scripts\Activate.ps1` for the environment. The default backend settings match the Compose database.

Start the frontend in a second terminal.

```bash
cd frontend
npm ci
npm run dev
```

Open [ShipCheck locally](http://localhost:3000) or explore the [local API docs](http://localhost:8000/docs).

## Environment variables

| Variable | Set on | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | Backend | SQLAlchemy connection string for PostgreSQL. Defaults to the local Compose database. |
| `GITHUB_TOKEN` | Backend | Optional server-side token for a higher GitHub API allowance. Public analyses can also use anonymous access. |
| `CORS_ORIGINS` | Backend | Comma-separated frontend origins. Local defaults include `http://localhost:3000` and `http://localhost:3001`. |
| `NEXT_PUBLIC_API_BASE` | Frontend | API origin included in the frontend build. Defaults to `http://localhost:8000`. |

## Deployment

The live frontend and API run on Railway. For another deployment, provision PostgreSQL, configure `DATABASE_URL`, apply the Alembic migrations, and start FastAPI. Set `CORS_ORIGINS` to the published frontend origin. Set `NEXT_PUBLIC_API_BASE` to the published API origin before building Next.js. [Live frontend](https://mindful-quietude-production.up.railway.app/) · [API health](https://shipcheck-repo-analyzer-production.up.railway.app/health)

## Project structure

| Path | Start here for |
| --- | --- |
| [frontend/src/app](frontend/src/app) | Landing page and report routes |
| [frontend/src/components](frontend/src/components) | Submission form, report UI, and interview questions |
| [backend/app/api](backend/app/api) | HTTP routes and response formats |
| [backend/app/services](backend/app/services) | GitHub reads, file selection, analysis, and report scoring |
| [backend/app/analyzers/code](backend/app/analyzers/code) | Language, dependency, complexity, and architecture checks |
| [backend/alembic](backend/alembic) | Database migrations |
| [infra](infra) | Local PostgreSQL configuration |
| [docs/qa](docs/qa) | Test plan, manual scenarios, and release checklist |

## Known limitations

- ShipCheck reads code and configuration without executing the submitted project. A detected test suite or CI workflow shows how the project is set up. Its latest execution result requires checking the repository’s own CI.
- Source inspection is limited to a sample. Large repositories, dynamic imports, and unsupported frameworks can leave gaps in the findings.
- Everyone with a report link can read it. Use the hosted demo for public repositories.
- Anonymous GitHub requests have a smaller allowance. A rejected token falls back to anonymous access for public reads, and exhausting the allowance can interrupt an analysis.

## Future improvements

A background queue would let a submission return immediately and expose analysis progress. Other open directions include user-scoped report history and optional model-assisted explanations of the rule-based findings.

## Author

**Ahmed Ali** · [GitHub](https://github.com/AhmedKamal-41)

---

<div align="center">

[Try ShipCheck](https://mindful-quietude-production.up.railway.app/) · [Explore the example report](https://mindful-quietude-production.up.railway.app/reports/dcac8a17-cc36-4720-bd72-01f794b106bc) · [Star this repository](https://github.com/AhmedKamal-41/ShipCheck-repo-analyzer)

</div>
