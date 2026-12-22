# GTM hygiene agent

A small Python pipeline that does four jobs a sales team usually does by hand:

1. **Deduplicates accounts** in a CRM export and merges only the pairs it is confident about.
2. **Enriches each account** (industry, headcount band, parent company) with an LLM, and validates the answer before using it.
3. **Scores accounts** with a rule that explains every point.
4. **Flags open deals** that need attention (stale, no next step, close date in the past, no amount) and writes one briefing per owner.

All data in this repo is synthetic. The generator invents companies from word lists and writes the correct answers to a separate file, so the pipeline can be measured against them.

## Quick start

Requires Python 3.12. The commands below are for PowerShell on Windows.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Run the offline demo (no API key needed) and the tests:

```powershell
python -m gtm demo
python -m pytest
```

`demo` generates synthetic data, runs the pipeline, and compares the results with the known answers.

### Using the Gemini enricher

This calls Google Gemini through the OpenAI Python SDK. No OpenAI account is needed.

Create a key at https://aistudio.google.com/apikey, then run with `--enricher gemini`:

```powershell
$env:GEMINI_API_KEY = "your-key-here"
python -m gtm generate   # skip if data/ already holds your export
python -m gtm run --enricher gemini
```

The model defaults to `gemini-3.8-flash`; override it with the `GEMINI_MODEL` environment variable. The enricher waits 6 seconds before each request to stay under free-tier rate limits; change this with `GEMINI_DELAY_SECONDS`.

Google's [Gemini API terms](https://ai.google.dev/gemini-api/terms) require paid services when you make an app available to users in the EEA, Switzerland or the UK.

## Outputs

Everything is written to `out/`, which is replaced on each run:

- `report.html`: one briefing per owner (open it in a browser).
- `gtm.db`: SQLite database with the tables `accounts`, `enrichment`, `scores`, `dup_pairs` and `deal_flags`.

Example query:

```sql
SELECT owner, kind, COUNT(*) FROM deal_flags GROUP BY owner, kind;
```

## How it works

| Module | What it does |
|---|---|
| `normalize.py` | Strips legal suffixes (GmbH, AG, KG), case, punctuation and umlauts before names are compared. |
| `dedupe.py` | Blocks on a shared name prefix or domain, scores pairs with fuzzy matching, then applies two rules. Score ≥ 90 is merged automatically. Score 75–89 goes to a review queue. Conflicting evidence (different domains or countries) caps a pair at 89, so it needs a human. |
| `enrich.py` | Two enrichers with one interface. `MockEnricher` uses keyword rules. `GeminiEnricher` asks for JSON, then `validate()` rejects any value outside the allowed lists, any confidence outside 0–1, and any missing reason. A failed parse or validation is retried once, then marked untrusted and sent to review. Confidence below 0.7 is also untrusted. The prompt tells the model to return `null` rather than guess a parent company. |
| `score.py` | Points for industry, headcount band, DACH location and having no open deal. Untrusted enrichment earns no industry or headcount points, and the reason says so. |
| `flags.py` | Checks open deals (Qualified, Proposal, Negotiation): no activity (stale after 21 days, stronger after 45), no next step, past close date, no amount. Deals are attached to the surviving account after merging. |
| `pipeline.py` | Runs the steps in order: dedupe → enrich → score → flag → store → report. |
| `evaluate.py` | Compares results with the answers the generator saved (demo only). |

## Results from the offline demo

Mock enricher, seed 7 (`python -m gtm demo`):

| Metric | Result |
|---|---:|
| Accounts in the export | 76 |
| Deals in the export | 40 |
| Unique accounts after merging | 50 |
| True duplicate pairs | 34 |
| Automatically merged pairs | 32 |
| Wrong automatic merges | 0 |
| True duplicates in the review queue | 1 |
| True duplicates missed entirely | 1 |
| Non-duplicates in the review queue | 6 |
| Open-deal flags | 51 |

The 27 tests all pass.

## Known limitations

- **The mock enricher's accuracy is not meaningful.** The synthetic names contain the keywords the mock looks for, so its 100% industry accuracy only confirms the plumbing works.
- **The Gemini enricher's accuracy on real companies is unmeasured.** Its parsing, validation, retry and failure handling are covered by tests using a fake client. A live run with a valid key still needs to be evaluated against labelled data.
- **Some wrong merges get through.** If one row has no domain and the other has no country, there is nothing to compare, so two different companies with the same normalised name can be auto-merged. This happened once in 10 synthetic seeds. A possible fix is to send identical names to review whenever either row lacks both a domain and a country.
- **Blocking uses the first three letters of the normalised name.** A typo in those letters means a pair is never compared. The generator avoids such typos; real data will not.
- **Name matching only.** Addresses, phone numbers and contact emails are not used.
- **CSV in, SQLite out.** There is no CRM connector yet (HubSpot, Salesforce, etc.).
- **Results are from synthetic data I designed**, so real CRM data should be expected to perform worse.

## Design decision: review threshold

The review threshold was lowered from 78 to 75 after one true duplicate ("Main Solar AG" vs "Main Solar Group", no domain) scored 77 and was missed. Across 10 synthetic seeds:

| Review threshold | Missed duplicates | Non-duplicates in review | Wrong auto-merges |
|---|---|---|---|
| 78 | 5 | 81 | 1 |
| 75 | 2 | 94 | 1 |
| 72 | 1 | 110 | 1 |

Going from 78 to 75 recovers 3 duplicates for 13 extra review items. Going further to 72 recovers 1 more for 16 extra items, which is a worse trade, so 75 was kept. The threshold does not affect automatic merges.

## Project layout

```
gtm/          pipeline package (one module per step)
tests/        pytest suite
data/         synthetic CRM export and answer key
out/          generated report and database (git-ignored)
```

## Interactive web app

The project also includes a local Streamlit interface for running the audit without using the command line. It provides CSV upload, Gemini or offline enrichment, account scores, deal-risk tables, duplicate review, enrichment confidence and downloadable reports.

Start the interface from the project root:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL shown in the terminal (usually `http://localhost:8501`). In the sidebar, choose **Gemini AI** and enter your Gemini API key for live enrichment, or choose **Offline demo** to use the mock enricher without an API key. You can also use the included synthetic sample dataset or upload both `accounts.csv` and `deals.csv`.

The app runs locally by default. Uploaded CSV data is processed in a temporary working directory and is not committed to the repository. When Gemini is enabled, company fields are sent to Google's Gemini API for enrichment. Do not upload sensitive customer data unless your organisation has approved that processing.


### Persistent Gemini enrichment cache

The Streamlit app caches successful Gemini enrichment results in a local SQLite database at `~/.gtm-hygiene-agent/enrichment_cache.sqlite3`. The cache key is based on the company name, domain, country, enricher and model. Re-uploading identical account data reuses saved results and avoids repeat Gemini requests; changing those company fields or the model triggers a fresh request. Failed or invalid responses are never cached.

To force Gemini to refresh every account, open **Advanced settings** in the sidebar and enable **Refresh cached Gemini enrichments** before running the audit. The cache stays on the local computer and is not uploaded with the project.
