# JobHunt AI Agent System

A multi-agent platform that fully automates and optimizes the job search process. Inspired by [career-ops](https://github.com/santifer/career-ops) and [personal-coach](https://github.com/ashim-khan-root/personal-coach).

## Features

- **10 Specialized Agents**: Profile Manager, Job Scanner, Job Evaluator, Resume Tailor, Cover Letter Writer, Application Handler, Networker, Interview Coach, Tracker & Reporter, Supervisor/Orchestrator
- **A-F + G Evaluation Framework**: 6-block evaluation (Role Summary, CV Match, Level Strategy, Comp Research, Customization Plan, Interview Plan) + Posting Legitimacy check
- **Archetype Detection**: Automatically classify jobs into archetypes (AI/ML, Backend, Frontend, DevOps, PM, etc.) for targeted evaluation
- **STAR+R Interview Prep**: Enhanced STAR format with Reflection component — signals seniority
- **Story Bank**: Reusable library of STAR+R stories across interviews
- **HTML CV Template**: Professional ATS-safe template with gradient design → PDF
- **Auto-Pipeline**: Paste a JD or URL → full evaluation + report + PDF + tracker in one shot
- **Canonical States**: Clean status management (Evaluated, Applied, Responded, Interview, Offer, Rejected, Discarded, SKIP)
- **Writing Style Calibration**: Extract user's voice from writing samples
- **Privacy-First**: Local SQLite storage, no unnecessary cloud dependencies
- **Dashboard**: Streamlit UI with funnel charts and metrics

## Quick Start

```bash
cd find-job-for-ashim
pip install -r jobhunt/requirements.txt

# Start interactive CLI
python -m jobhunt.main

# Or use specific commands
python -m jobhunt.main setup          # Multi-step profile wizard
python -m jobhunt.main scan python    # Search for Python jobs
python -m jobhunt.main evaluate       # Score pending jobs (A-F + G)
python -m jobhunt.main dashboard      # Show stats
python -m jobhunt.main dashboard-ui   # Launch Streamlit dashboard
```

## Paste a JD → Auto-Pipeline

Simply paste a job description or URL and the system automatically:
1. Detects the job archetype
2. Runs full A-F + G evaluation with scoring
3. Checks posting legitimacy
4. Generates a detailed report (.md)
5. Creates tailored resume (HTML → PDF)
6. Drafts cover letter with JD-mapped proof points
7. Records everything in the tracker

## Architecture

```
┌─────────────────────────────────────────────┐
│              Supervisor/Orchestrator         │
│    (Intent Classification + Auto-Pipeline)   │
├──────┬──────┬──────┬──────┬──────┬──────────┤
│Profile│Scanner│Evaluator│Resume│CoverLetter│
│Manager│      │(A-F+G)│Tailor│Writer│          │
├──────┼──────┼──────┼──────┼──────┼──────────┤
│App    │Net-  │Interview│Track-│  Skills     │
│Handler│work-│Coach    │  er  │  Layer      │
│       │ er  │(STAR+R) │      │              │
├──────┴──────┴──────┴──────┴──────┴──────────┤
│              Memory Layer                    │
│     SQLite + ChromaDB Vector Store           │
└─────────────────────────────────────────────┘
```

## Agent Reference

| Agent | Command | Description |
|-------|---------|-------------|
| Profile Manager | `setup profile` | Multi-step wizard with narrative, superpowers, proof points |
| Job Scanner | `search <query>` | Multi-source scan with liveness verification |
| Job Evaluator | `evaluate` / `rank` | A-F + G evaluation with archetype detection |
| Resume Tailor | `tailor <job_id>` | HTML template → PDF with ATS optimization |
| Cover Letter | `cover letter <job_id>` | JD-mapped proof points, gap detection |
| Application Handler | `apply` / `applications` | Canonical states, follow-up cadence |
| Networker | `network <action>` | LinkedIn, referrals, cold emails |
| Interview Coach | `interview questions` / `mock` | STAR+R, story bank, red flag prep, company research |
| Tracker | `dashboard` / `daily` / `weekly` | Metrics, funnel charts, batch TSV format |

## Skills

| Skill | Purpose |
|-------|---------|
| `resume_generator` | HTML template rendering + PDF generation |
| `web_scraper` | Job board scraping with rate limiting |
| `jd_parser` | Job description parsing and keyword extraction |
| `ats_scorer` | ATS compatibility scoring (5 dimensions) |
| `email_generator` | Application answers, follow-ups, negotiation scripts |
| `company_research` | Company intel for interview prep |
| `calendar_integ` | Interview scheduling |
| `chart_generator` | Plotly funnel charts + score distributions |

## Key Improvements from career-ops

- **A-F + G Evaluation**: Structured 6-block evaluation with legitimacy check
- **Archetype Detection**: Classify jobs for targeted matching
- **STAR+R Format**: Reflection component separates senior from junior
- **HTML CV Template**: Professional ATS-safe design
- **Canonical States**: Clean status management
- **Auto-Pipeline**: One-paste full evaluation workflow
- **Banned Phrases**: Anti-AI-slop guardrail for authentic writing

## Data

All data is stored locally in `data/`:
- `jobhunt.db` — SQLite database (jobs, apps, evaluations, sessions, interviews)
- `.chromadb/` — Vector embeddings for semantic search
- `profiles/` — User profile data + YAML config
- `resumes/` — HTML templates + generated resumes
- `interview-prep/` — STAR+R story bank
- `reports/` — Evaluation reports
- `applications/` — Application packages
