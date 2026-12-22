# GTM Hygiene Agent

<p align="left">
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.12-3776AB?style=flat&logo=python&logoColor=white" alt="Python 3.12"></a>
  <a href="https://streamlit.io/"><img src="https://img.shields.io/badge/Streamlit-Web%20App-FF4B4B?style=flat&logo=streamlit&logoColor=white" alt="Streamlit"></a>
  <a href="https://ai.google.dev/"><img src="https://img.shields.io/badge/Google%20Gemini-AI%20Enrichment-8E75B2?style=flat&logo=googlegemini&logoColor=white" alt="Google Gemini"></a>
  <a href="https://www.sqlite.org/"><img src="https://img.shields.io/badge/SQLite-Local%20Cache-003B57?style=flat&logo=sqlite&logoColor=white" alt="SQLite"></a>
  <a href="https://github.com/rapidfuzz/RapidFuzz"><img src="https://img.shields.io/badge/RapidFuzz-Fuzzy%20Matching-2F6F9F?style=flat" alt="RapidFuzz"></a>
  <a href="https://pytest.org/"><img src="https://img.shields.io/badge/pytest-Tests-0A9EDC?style=flat&logo=pytest&logoColor=white" alt="pytest"></a>
  <a href="https://github.com/"><img src="https://img.shields.io/badge/GitHub-Version%20Control-181717?style=flat&logo=github&logoColor=white" alt="GitHub"></a>
</p>


A Streamlit application for cleaning CRM account data, enriching company
records with Google Gemini, prioritising accounts, and identifying deals
that need sales-team attention.

**Live demo:**
https://gtm-hygiene-agent-envket6vkleyazzpnoeepd.streamlit.app/\
**Source code:** https://github.com/aniket12july/gtm-hygiene-agent

> The hosted demo uses the configuration and sample data available in
> this repository. Do not upload confidential customer or CRM data to a
> public demo.

## What it does

The application brings several common go-to-market (GTM) data-hygiene
tasks into one workflow:

-   **CSV input:** Upload account and deal exports for analysis.
-   **Duplicate account detection:** Normalises company names and uses
    fuzzy matching to identify likely duplicate records.
-   **Review-first matching:** Separates high-confidence matches from
    pairs that need human review rather than treating every similar name
    as a duplicate.
-   **AI enrichment:** Uses Google Gemini to help enrich account
    information such as industry, employee/headcount band, and parent
    company. Enrichment output is validated before it is used.
-   **Account prioritisation:** Scores and ranks accounts using
    configurable business rules and explains the scoring factors.
-   **Deal hygiene checks:** Flags open deals with issues such as stale
    activity, missing next steps, past close dates, missing amounts, and
    large deals that have gone quiet.
-   **Owner-level summaries:** Shows a limited number of top accounts
    for each owner. The "Top accounts per owner" setting controls how
    many are shown for each owner.
-   **Offline demo:** Runs the workflow without making Gemini API calls.
-   **Gemini request pacing:** The delay setting controls the wait
    between Gemini requests to help manage API rate limits.

## Demo

Open the hosted application:

[Launch GTM Hygiene
Agent](https://gtm-hygiene-agent-envket6vkleyazzpnoeepd.streamlit.app/)

Suggested demo flow:

1.  Open the app.
2.  Upload the sample `accounts.csv` and `deals.csv` files, or use the
    app's available demo data.
3.  Run **Offline Demo** first to see the local analysis workflow
    without API calls.
4.  Select **Gemini AI** to run AI-assisted account enrichment.
5.  Review duplicate candidates, account scores, deal flags, and owner
    summaries.

Gemini results depend on API availability, model behaviour, request
limits, and the quality of the input data. AI-enriched company details
should be reviewed before being used for business decisions.

## Technology stack

  -----------------------------------------------------------------------
  Area                    Technology              Purpose
  ----------------------- ----------------------- -----------------------
  Language                Python                  Application and
                                                  data-processing logic

  Web application         Streamlit               Interactive user
                                                  interface and hosted
                                                  demo

  AI enrichment           Google Gemini API       Account/company
                                                  enrichment

  API client              OpenAI Python SDK       Sends chat-completion
                          (Gemini                 requests to Gemini
                          OpenAI-compatible       
                          endpoint)               

  Data processing         Python data-processing  Reads and transforms
                          libraries used by the   account/deal CSV data
                          project                 

  Fuzzy matching          RapidFuzz               Similarity scoring for
                                                  potential duplicate
                                                  account names

  Local data/cache        SQLite                  Local database and
                                                  enrichment-cache
                                                  storage where
                                                  configured

  Testing                 pytest                  Automated tests for
                                                  core logic
  -----------------------------------------------------------------------

The project uses Gemini through Google's OpenAI-compatible API endpoint.
It does **not** require an OpenAI API key for Gemini calls.

## Architecture

``` text
User
 |
 v
Streamlit application
 |
 +--> CSV upload and validation
 |
 +--> Account normalisation and duplicate detection
 |
 +--> Gemini enrichment (optional)
 |       |
 |       +--> Enrichment validation
 |
 +--> Account scoring and prioritisation
 |
 +--> Open-deal hygiene checks
 |
 v
Results and owner-level summaries
```

The offline mode skips Gemini API requests and uses the project's
local/demo enrichment path.

## Repository structure

``` text
gtm-hygiene-agent/
├── app.py                 # Streamlit application entry point
├── gtm/                   # Core GTM processing modules
│   ├── enrich.py          # Enrichment providers and validation
│   ├── pipeline.py        # Main processing workflow
│   ├── __main__.py        # Command-line entry point
│   ├── dedupe.py          # Duplicate detection
│   ├── normalize.py       # Account-name normalisation
│   ├── score.py           # Account scoring
│   └── flags.py           # Deal hygiene flags
├── data/                  # Example input data
├── tests/                 # Automated tests
├── requirements.txt       # Python dependencies
└── README.md
```

Some filenames or modules may differ between project revisions; the
repository is the source of truth.

## Run locally

### Requirements

-   Python 3.12 recommended
-   Git
-   A Google Gemini API key for AI enrichment (not needed for offline
    mode)

### 1. Clone the repository

``` bash
git clone https://github.com/aniket12july/gtm-hygiene-agent.git
cd gtm-hygiene-agent
```

### 2. Create and activate a virtual environment

**Windows PowerShell:**

``` powershell
py -3.12 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

``` powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Run the automated tests

``` powershell
python -m pytest
```

### 5. Start the Streamlit application

``` powershell
python -m streamlit run app.py
```

Streamlit will print a local URL, usually `http://localhost:8501`.

## Configure Gemini

Create a Gemini API key in [Google AI
Studio](https://aistudio.google.com/app/apikey).

For local PowerShell use, set the key for the current terminal session:

``` powershell
$env:GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
```

Then start the Streamlit application:

``` powershell
python -m streamlit run app.py
```

The application must be configured to read `GEMINI_API_KEY` for this
environment variable to take effect. Keep the key private. Do not commit
it to Git or include it in screenshots, logs, or public issue reports.

## Deploy on Streamlit Community Cloud

The live demo is hosted on Streamlit Community Cloud and is connected to
the GitHub repository.

To create or redeploy the app:

1.  Open [Streamlit Community Cloud](https://share.streamlit.io/).
2.  Sign in with GitHub.
3.  Create an app and select this repository.
4.  Select the `main` branch.
5.  Set the main file path to `app.py`.
6.  Add the Gemini API key under the app's **Secrets** settings:

``` toml
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY"
```

7.  Deploy the application.

After deployment, pushes to the configured GitHub branch can trigger an
app update. Check the Streamlit app logs if the build or startup fails.

## Configuration notes

-   **Delay between Gemini requests (seconds):** Sets the wait between
    consecutive Gemini API requests. A longer delay can reduce request
    frequency but increases total run time.
-   **Top accounts per owner:** Sets the number of top-ranked accounts
    displayed for each account owner.
-   **Gemini model:** The model is selected by the application
    configuration. Check the current code and deployment settings before
    documenting or changing the model name.

## Caching and persistence

The project has a local SQLite-based enrichment cache in the version
that includes the caching feature. It is useful for local runs because
cached results can be reused between runs on the same computer.

**Cloud-hosting limitation:** A SQLite file stored on the Streamlit
Community Cloud app filesystem should not be treated as durable storage.
App restarts, rebuilds, or instance changes can cause local files to be
lost. A persistent external database (for example, Supabase/PostgreSQL)
would need to be implemented and configured before claiming that cloud
cache entries survive restarts.

Supabase is **not documented here as an active integration**. Only add
it to this README after the application code has been connected to a
Supabase project and the integration has been tested.

## Security and responsible use

-   Never commit `.env`, API keys, service-role keys, database
    passwords, or other secrets.
-   Store hosted credentials in Streamlit Community Cloud **Secrets**.
-   Use synthetic or anonymised data in public demos.
-   Review AI-generated enrichment before relying on it.
-   Do not upload personal, confidential, regulated, or
    customer-sensitive data unless you have permission and an
    appropriate data-handling setup.
-   Apply least-privilege access controls to any database added to the
    project.

Recommended `.gitignore` entries:

``` gitignore
.env
.streamlit/secrets.toml
.venv/
__pycache__/
*.py[cod]
*.sqlite3
.pytest_cache/
```

## Testing

Run the test suite with:

``` powershell
python -m pytest
```

The tests cover core processing behaviour, including enrichment and
pipeline logic. Run the tests after changing matching thresholds,
enrichment validation, scoring rules, or deal-flag conditions.

## Known limitations

-   Fuzzy matching can produce false positives and false negatives;
    review uncertain pairs before merging CRM records.
-   Gemini enrichment depends on API quotas, latency, model
    availability, and input quality.
-   AI-generated company information can be incomplete or incorrect and
    should be verified.
-   Request delays make Gemini processing slower as the number of unique
    accounts increases.
-   Local SQLite caching is not durable cloud storage on Streamlit
    Community Cloud.
-   The application is a decision-support and data-quality tool; it does
    not replace CRM governance or human review.

## Future improvements

-   Persistent cloud caching using a managed PostgreSQL database.
-   More detailed progress reporting during Gemini enrichment.
-   Configurable enrichment refresh and cache invalidation controls.
-   Additional CRM export formats and integrations.
-   More evaluation datasets for measuring duplicate-detection quality.

## Author

**Aniket**\
M.Sc. Web and Data Science

-   GitHub: [aniket12july](https://github.com/aniket12july)
-   Project repository:
    [gtm-hygiene-agent](https://github.com/aniket12july/gtm-hygiene-agent)
-   Live demo: [GTM Hygiene
    Agent](https://gtm-hygiene-agent-envket6vkleyazzpnoeepd.streamlit.app/)

------------------------------------------------------------------------

*Built as a portfolio project to explore CRM data quality, fuzzy entity
resolution, AI-assisted enrichment, account prioritisation, and sales
pipeline hygiene.*
