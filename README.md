# FDA Drug Recall Quality Intelligence Pipeline

**Live dashboard:** [Tableau Public](https://public.tableau.com/views/FDA_Recalls/FDARecallDashboard)

**Which manufacturing failures drive FDA drug recalls, especially for sterile injectables, and which are getting worse?**

A QA or compliance lead deciding where to focus CGMP audits needs that answer by root cause, not as 15,000+ free-text recall notices. This project pulls every FDA drug enforcement report weekly, models it into a tested star schema, uses an LLM to tag each free-text recall reason with a root cause (checked against hand labels), and presents the answer in Tableau.

`AWS Lambda · S3 · EventBridge · Snowflake · dbt (incremental, snapshots, macros, unit tests) · DuckDB · Python · Claude API · Tableau · GitHub Actions`

---

## Architecture

```mermaid
flowchart LR
    A[openFDA drug enforcement API] -->|weekly, incremental| B[AWS Lambda<br/>EventBridge schedule]
    B -->|NDJSON + manifest| C[(S3 bronze)]
    C -->|COPY INTO, weekly task| D[(Snowflake RAW)]
    D --> E[dbt staging<br/>typed, deduplicated]
    G[LLM root-cause tagger<br/>+ keyword baseline] -->|tags per distinct reason| D
    E --> F[dbt marts<br/>star schema]
    E --> S[dbt snapshot<br/>status history, SCD2]
    F --> T[Tableau Public dashboard]
```

Local development runs the same dbt project on DuckDB, so everything can be built and tested for free before touching the cloud.

## Data

[openFDA drug enforcement reports](https://open.fda.gov/apis/drug/enforcement/): every FDA drug recall reported since June 2012 (about 18,000), with recall class (I is the most serious), firm, product, dates, status and a free-text `reason_for_recall`. FDA updates it weekly.

Two things about this source shaped the design:

- **The API only shows the current state.** When a recall moves from Ongoing to Terminated, the old status is gone. The weekly job therefore re-pulls every Ongoing recall, and a dbt snapshot keeps the history (SCD Type 2).
- **Root cause is buried in free text** ("CGMP Deviations: presence of particulate matter in vials"). Without a consistent category there is no trend to analyze, which is the same problem as categorizing 50+ free-text downtime reasons on a packaging line.

## Data model

```mermaid
erDiagram
    fct_recall_event }o--|| dim_firm : firm_key
    fct_recall_event }o--|| dim_product : product_key
    fct_recall_event }o--|| dim_root_cause : root_cause_code
    fct_recall_event }o--|| dim_classification : classification
    fct_recall_event }o--|| dim_date : report_date
    fct_recall_event {
        string recall_number PK
        string firm_key FK
        string product_key FK
        string root_cause_code FK
        date report_date FK
        string status
        boolean is_class_1
        boolean is_injectable
        int days_to_termination
    }
```

| Layer | Models | Notes |
| --- | --- | --- |
| Raw (bronze) | `raw.drug_enforcement`, `raw.recall_reason_classifications` | Append-only, all strings, source freshness checked |
| Staging | `stg_openfda__drug_enforcement`, `stg_recall_reason_classifications` | Latest version per recall, dates parsed, firm names normalized |
| Intermediate | `int_reason_root_cause`, `int_recalls_enriched` | LLM tag preferred over keyword tag; injectable flag; cycle times |
| Marts (gold) | `fct_recall_event` + 5 dimensions, `mart_root_cause_monthly` | Fact is **incremental** (merge on `recall_number`) |
| Snapshot | `snap_recall_status` | Status, class and termination date history |

### dbt features used

- **Incremental model** with `merge` on Snowflake and `delete+insert` on DuckDB, a lookback window for late changes, and an idempotency check in CI.
- **Snapshot** (check strategy) for recall status history.
- **Cross-database macros** with `adapter.dispatch` (date parsing, regex, date diff, date spine), so the same models run on DuckDB and Snowflake.
- **Custom generic tests:** `not_in_future`, `date_not_before`, `in_range`, and `row_count_matches_source` (every recall in staging reaches the fact table).
- **Unit tests** for the root-cause precedence rule and the injectable flag.
- **Source freshness**, **seeds** generated from one taxonomy file, **exposures** for the dashboard, and analyses that answer the business questions.

## Data quality

| Check | Where | Catches |
| --- | --- | --- |
| Freshness: warn at 8 days, error at 15 | dbt source | A missed weekly run |
| Unique + not null `recall_number` at every layer | dbt tests | Duplicate loads |
| Dates parse and are not in the future | `not_in_future` | Malformed YYYYMMDD strings |
| Termination is not before initiation | `date_not_before` | Bad source dates (warn) |
| Every fact key exists in its dimension | `relationships` | Orphan rows in Tableau |
| Staging and fact row counts match | `row_count_matches_source` | Rows silently dropped by joins |
| Rows with no recall_number or a bad report_date go to `stg_openfda__quarantine` | dbt staging | One real case in the first run: a November 2026 sterility recall published without a number |
| Rows loaded per file vs the Lambda manifest | `infra/snowflake/02_load.sql` | Partial S3 loads |
| Taxonomy seed equals `taxonomy.yml` | CI | Category drift between Python and SQL |

## GenAI: root-cause tagging

`genai/classify_llm.py` sends each **distinct** recall reason (many recalls share wording) to Claude in batches of 25, with the 15-category taxonomy in `genai/taxonomy.yml` and structured output so every answer is a valid category code with a confidence score. A rule-based keyword tagger is the baseline and the fallback for anything not yet classified.

The LLM is only trusted after it is measured:

1. `python -m genai.make_label_sample` draws 200 distinct reasons, stratified so rare categories appear.
2. I label them by hand (`genai/labels/hand_labeled_sample.csv`).
3. `python -m genai.evaluate` scores both methods on accuracy and macro F1 and lists the most common confusions in `docs/genai_evaluation.md`.

| Method | Accuracy | Macro F1 |
| --- | --- | --- |
| LLM | _pending first full run_ | |
| Keyword baseline | _pending first full run_ | |

## Findings

**Preliminary:** root causes below come from the keyword baseline (7% of recalls tagged Other). They will be re-run after the LLM tagging step is checked against hand labels. Data: 18,201 FDA drug recalls reported June 2012 to November 2026 (first run, December 2026).

1. **Particulate matter is the top cause of the most serious injectable recalls.** Of 98 Class I injectable recalls reported in 2021 to 2025, 37 (38%) were for particulate or foreign matter, followed by labeling (21, 21%) and sterility assurance (20, 20%). Across all drug recalls in the same years, particulates are only 3%.
2. **Particulate and potency problems in injectables are rising.** Injectable particulate recalls nearly doubled, from 33 in 2020 to 2022 to 64 in 2023 to 2025 (+94%). Subpotent or superpotent injectable recalls went from 22 to 43 (+95%). Temperature excursions fell from 21 to 3.
3. **Microbial contamination recalls stay open longest:** a median of 1,279 days from initiation to termination, about twice the 613 days for sterility-assurance recalls.
4. **Recalls are concentrated in repeat firms.** The 514 firms with 5 or more recalls account for 91% of all recalls. openFDA counts one recall per product, so a single event with many products inflates this; `recall_events` in the analysis counts distinct events as a check.

Full tables: [docs/findings.md](docs/findings.md).

## Recommendation

_Preliminary, pending the LLM re-run._ A sterile-injectables QA team should put particulate control first in its CGMP audit plan (component quality and visual inspection), because it is both the largest Class I injectable cause and the fastest growing. Potency and assay controls come second, since they are rising almost as fast. Sterility assurance remains a baseline expectation rather than the main gap.

## Dashboard

[Open the dashboard on Tableau Public](https://public.tableau.com/views/FDA_Recalls/FDARecallDashboard). Build guide: [tableau/README.md](tableau/README.md).

---

## Run it

### Local, free (DuckDB)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp dbt/profiles.example.yml dbt/profiles.yml && export DBT_PROFILES_DIR=$PWD/dbt

make backfill        # full openFDA history into data/recalls.duckdb + keyword tags (under a minute)
make dbt-build       # seeds, models, tests, snapshot
python -m genai.classify_llm --db data/recalls.duckdb --dry-run   # shows request count first
python -m genai.classify_llm --db data/recalls.duckdb             # needs `ant auth login` or ANTHROPIC_API_KEY
make dbt-build
make findings
python -m reports.export_for_tableau
```

### Cloud (AWS + Snowflake)

1. Deploy the ingestion stack: [infra/aws/README.md](infra/aws/README.md).
2. Run [infra/snowflake/01_setup.sql](infra/snowflake/01_setup.sql), finish the IAM trust step it describes, then [02_load.sql](infra/snowflake/02_load.sql).
3. `cd dbt && dbt build --target prod && dbt snapshot --target prod`.
4. Tag reasons in Snowflake: `python -m genai.keyword_baseline` and `python -m genai.classify_llm` (no `--db`, uses `SNOWFLAKE_*` env vars).

### Tests

`make ci` runs the Python unit tests, loads a **synthetic** 48-row fixture (`tests/fixtures/sample_enforcement.json`, fictional firms) into DuckDB and runs every dbt model, data test, unit test and the snapshot. The fixture exists only for tests; no finding comes from it.

## Repository layout

```
ingestion/          openFDA client, flattening, Lambda handler, local loader
infra/aws/          SAM template (Lambda, S3, EventBridge, alarm, Snowflake read role)
infra/snowflake/    warehouse, storage integration, stage, raw tables, weekly COPY task
genai/              taxonomy, keyword baseline, LLM tagger, labeling sample, evaluation
dbt/                staging, intermediate, marts, snapshot, macros, custom tests, analyses
reports/            findings generator, Tableau export
tableau/            dashboard build guide
tests/              Python unit tests and the synthetic fixture
```
