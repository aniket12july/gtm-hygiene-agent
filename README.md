# GTM Hygiene Agent

<p align="left">
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.12-3776AB?style=flat&logo=python&logoColor=white" alt="Python 3.12"></a>
  <a href="https://streamlit.io/"><img src="https://img.shields.io/badge/Streamlit-Web%20App-FF4B4B?style=flat&logo=streamlit&logoColor=white" alt="Streamlit"></a>
  <a href="https://ai.google.dev/"><img src="https://img.shields.io/badge/Google%20Gemini-AI%20Enrichment-8E75B2?style=flat&logo=googlegemini&logoColor=white" alt="Google Gemini"></a>
  <a href="https://supabase.com/"><img src="https://img.shields.io/badge/Supabase-Cloud%20Cache-3FCF8E?style=flat&logo=supabase&logoColor=white" alt="Supabase cache"></a>
  <a href="https://github.com/rapidfuzz/RapidFuzz"><img src="https://img.shields.io/badge/RapidFuzz-Fuzzy%20Matching-2F6F9F?style=flat" alt="RapidFuzz"></a>
  <a href="https://pytest.org/"><img src="https://img.shields.io/badge/pytest-Testing-0A9EDC?style=flat&logo=pytest&logoColor=white" alt="pytest"></a>
  <a href="https://pandas.pydata.org/"><img src="https://img.shields.io/badge/pandas-Data%20Processing-150458?style=flat&logo=pandas&logoColor=white" alt="pandas"></a>
  <a href="https://www.sqlite.org/"><img src="https://img.shields.io/badge/SQLite-Local%20Storage-003B57?style=flat&logo=sqlite&logoColor=white" alt="SQLite"></a>
  <a href="https://github.com/openai/openai-python"><img src="https://img.shields.io/badge/OpenAI%20SDK-Gemini%20Client-412991?style=flat" alt="OpenAI SDK"></a>
  <a href="https://share.streamlit.io/"><img src="https://img.shields.io/badge/Streamlit%20Cloud-Hosting-FF4B4B?style=flat&logo=streamlit&logoColor=white" alt="Streamlit Cloud"></a>
  <a href="https://git-scm.com/"><img src="https://img.shields.io/badge/Git-Version%20Control-F05032?style=flat&logo=git&logoColor=white" alt="Git"></a>
  <a href="https://github.com/aniket12july/gtm-hygiene-agent"><img src="https://img.shields.io/badge/GitHub-Source%20Code-181717?style=flat&logo=github&logoColor=white" alt="GitHub"></a>
</p>

**An interactive CRM data-quality and sales-prioritisation application.** It identifies duplicate accounts, enriches company records with AI, ranks accounts, and flags deals that need attention.

<p>
  <a href="https://gtm-hygiene-agent-envket6vkleyazzpnoeepd.streamlit.app/"><strong>Live Demo</strong></a> ·
  <a href="https://github.com/aniket12july/gtm-hygiene-agent"><strong>Source Code</strong></a>
</p>

> **Demo note:** Use the sample/demo data for evaluation. Do not upload confidential customer, personal, or sensitive CRM information to a public demo.

---

## Overview

CRM data is often duplicated, incomplete and hard to prioritise. I built a Streamlit dashboard that takes account and deal CSV files, finds likely duplicate accounts, adds company details with Google Gemini, scores accounts and flags deals that need attention. Validated Gemini results are cached in Supabase, so they can be reused after the app restarts.

## What the application does

| Capability | What it does |
|---|---|
| CSV ingestion | Accepts account and deal exports for processing. |
| Account normalisation | Standardises company names before matching. |
| Duplicate detection | Uses fuzzy matching to find likely duplicate company records. |
| Human review workflow | Separates high-confidence matches from uncertain pairs that need review. |
| AI company enrichment | Uses Google Gemini to enrich company information, including industry, employee-size band, and parent company. |
| Enrichment validation | Validates AI-generated output before it is used downstream. |
| Account prioritisation | Scores and ranks accounts using business rules, with explainable scoring factors. |
| Deal hygiene checks | Flags stale activity, missing next steps, past close dates and missing amounts. |
| Owner-level summaries | Lists priority accounts and deal issues by owner in the downloadable HTML report. |
| Offline demo | Allows users to explore the workflow without making Gemini API calls. |

## Live demo

**[Launch the GTM Hygiene Agent](https://gtm-hygiene-agent-envket6vkleyazzpnoeepd.streamlit.app/)**

Suggested evaluation flow:

1. Open the live application.
2. Keep **Use included sample dataset** on, or upload non-sensitive account and deal CSV files.
3. Select **Offline demo** and click **Run hygiene audit**. No API key is needed.
4. To try AI enrichment, select **Gemini AI** and paste your own Gemini API key.
5. Review duplicate candidates, enrichment results, account scores, deal flags, and the HTML report.

Gemini results depend on API availability, model behaviour, rate limits, and input quality. Review enriched company details before using them in business decisions.

## Architecture

```text
                    Account & Deal CSV Files
                              |
                              v
                    Streamlit Application
                              |
                    Input Validation
                              |
                              v
                    Account Normalisation
                              |
                              v
                    Duplicate Detection
                    (RapidFuzz matching)
                              |
                 +------------+------------+
                 |                         |
           Match candidates          Human review
                 |
                 v
          Company Enrichment <------ Google Gemini
                 |
          Output Validation
                 |
          +------+----------------+
          |                       |
          v                       v
    Account Scoring         Deal Hygiene Checks
          |                       |
          +-----------+-----------+
                      |
                      v
          Streamlit results, HTML report, SQLite database

    Gemini result cache: local SQLite + Supabase
```

The offline demo follows the local/demo enrichment path and skips Gemini API requests.

## Technology stack

| Area | Technology | Role |
|---|---|---|
| Language | Python 3.12 | Application and data-processing logic |
| Web application | Streamlit | Interactive dashboard and hosted application |
| AI enrichment | Google Gemini API | Company/account enrichment |
| API client | OpenAI Python SDK | Communicates with Gemini through its OpenAI-compatible endpoint |
| Cloud cache | Supabase (PostgreSQL) | Stores validated Gemini results so they survive app restarts |
| Local storage | SQLite | Stores each run’s results and a local Gemini cache |
| Fuzzy matching | RapidFuzz | Similarity scoring for potential duplicate account names |
| Testing | pytest | Automated tests for core application logic |
| Hosting | Streamlit Community Cloud | Public demo deployment |
| Version control | Git and GitHub | Source control |

Gemini is accessed through Google's OpenAI-compatible API endpoint. A Gemini API key is used; an OpenAI API key is not required for Gemini calls.

## Data storage and handling

- **Supabase:** Caches validated Gemini results, including company names. It can be reused after the app restarts.
- **SQLite:** Holds each run’s results and a local copy of the Gemini cache. On Streamlit Community Cloud, local files are not durable.

Files are processed on the app server. Gemini mode sends company name, website and country to Google. Offline demo mode uses neither Gemini nor Supabase.

## Run locally

### Requirements

- Python 3.12 recommended
- Git
- A Google Gemini API key for AI enrichment
- A Supabase project, only if you want the cloud cache

### 1. Clone the repository

```bash
git clone https://github.com/aniket12july/gtm-hygiene-agent.git
cd gtm-hygiene-agent
```

### 2. Create and activate a virtual environment

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Set up Supabase (optional)

Without Supabase, the app uses only the local cache. To enable it, run this in the Supabase SQL Editor:

```sql
CREATE TABLE public.enrichment_cache (
    cache_key TEXT PRIMARY KEY,
    account_id TEXT,
    company_name TEXT,
    model TEXT,
    enrichment JSONB NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

ALTER TABLE public.enrichment_cache ENABLE ROW LEVEL SECURITY;
GRANT USAGE ON SCHEMA public TO service_role;
GRANT SELECT, INSERT, UPDATE ON public.enrichment_cache TO service_role;
```

Then add your project URL and secret key to `.streamlit/secrets.toml`. Never commit this file.

```toml
SUPABASE_URL = "your project URL"
SUPABASE_KEY = "your secret key"
```

The Gemini API key is entered in the app’s sidebar.

### 5. Run tests

```powershell
python -m pytest
```

### 6. Start the application

```powershell
python -m streamlit run app.py
```

Streamlit will print a local URL, usually `http://localhost:8501`.

## Deployment

The public demo is hosted on **Streamlit Community Cloud** and connected to the GitHub repository.

To deploy your own instance:

1. Open [Streamlit Community Cloud](https://share.streamlit.io/).
2. Sign in with GitHub and create a new app.
3. Select this repository and the intended branch.
4. Set the app entry point to `app.py`.
5. To enable the cloud cache, add `SUPABASE_URL` and `SUPABASE_KEY` in the app's **Secrets** settings.
6. Deploy the application and check the deployment logs if startup fails.

For security, never place API keys or database credentials directly in source code.

## Responsible use and limitations

- Fuzzy matching can produce false positives and false negatives. Review uncertain matches before merging CRM records.
- AI-generated company information can be incomplete or incorrect. Verify enrichment results before relying on them.
- Gemini availability, latency, and rate limits can affect enrichment time.
- The quality of account matching and prioritisation depends on the completeness and accuracy of the source CRM data.
- The application is a decision-support tool. It does not replace human review, CRM governance, or sales-team judgement.
- Use synthetic, anonymised, or otherwise approved data in public demonstrations.

## Author

**Aniket**  
M.Sc. Web and Data Science

- GitHub: [aniket12july](https://github.com/aniket12july)
- Repository: [gtm-hygiene-agent](https://github.com/aniket12july/gtm-hygiene-agent)
- Live application: [GTM Hygiene Agent](https://gtm-hygiene-agent-envket6vkleyazzpnoeepd.streamlit.app/)

---

*Portfolio project exploring CRM data quality, fuzzy entity resolution, AI-assisted enrichment, account prioritisation, and sales pipeline hygiene.*
