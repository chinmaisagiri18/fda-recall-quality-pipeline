# FDA Drug Recall Quality Intelligence Pipeline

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

[openFDA drug enforcement reports](https://open.fda.gov/apis/drug/enforcement/): every FDA drug recall since 2004, with recall class (I is the most serious), firm, product, dates, status and a free-text `reason_for_recall`. FDA updates it weekly.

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

_Pending the first full run on real data. `make findings` writes them to [docs/findings.md](docs/findings.md); the summary goes here._

The analyses answer four questions:

1. Which root causes drive Class I injectable recalls, and how does that compare with all recalls?
2. Which injectable root causes are rising (last 3 full years vs the 3 before)?
3. How long do recalls stay open, by root cause?
4. How concentrated are recalls among repeat firms?

## Recommendation

_Written after the findings: which two or three failure modes a sterile-injectables QA team should prioritize in CGMP audits, and the evidence for each._

## Dashboard

_Tableau Public link and screenshot go here._ Build guide: [tableau/README.md](tableau/README.md).

---

## Run it

### Local, free (DuckDB)

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp dbt/profiles.example.yml dbt/profiles.yml && export DBT_PROFILES_DIR=$PWD/dbt

make backfill        # full openFDA history into data/recalls.duckdb + keyword tags (a few minutes)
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
