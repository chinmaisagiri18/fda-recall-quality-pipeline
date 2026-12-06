# Tableau dashboard: build guide

The dashboard is built by hand in Tableau from the gold tables. Works with the
free Tableau edition (Tableau Public / Desktop Free Edition), which publishes to
Tableau Public so anyone can open it from your resume.

## 1. Get the data

```bash
python -m reports.export_for_tableau            # local DuckDB -> tableau/data/*.csv
# or, after the Snowflake run:
python -m reports.export_for_tableau --snowflake
```

With a full Tableau Desktop license (for example a student license) you can
connect to Snowflake directly instead: server `<account>.snowflakecomputing.com`,
warehouse `RECALLS_WH`, database `RECALLS`, schema `MARTS`.

## 2. Model the star schema (Data Source tab)

Drag `fct_recall_event.csv` onto the canvas first, then add each dimension as a
**relationship** (the noodle, not a join) so Tableau keeps each table at its own grain:

| Dimension | Relationship |
| --- | --- |
| dim_firm | firm_key = firm_key |
| dim_product | product_key = product_key |
| dim_root_cause | root_cause_code = root_cause_code |
| dim_classification | classification = classification |
| dim_date | report_date = date_day |

Add `mart_root_cause_monthly.csv` as a second, separate data source for the trend view.
Screenshot this canvas for the repo README: it shows the star schema.

## 3. Calculated fields

```
// Class I share
SUM(IF [is_class_1] THEN 1 ELSE 0 END) / SUM([recall_count])

// Injectable share
SUM(IF [is_injectable] THEN 1 ELSE 0 END) / SUM([recall_count])

// Median days to close (terminated recalls only)
MEDIAN(IF [status] = "Terminated" THEN [days_to_termination] END)

// Recalls, last 3 full years
SUM(IF YEAR([report_date]) >= YEAR(TODAY()) - 3 AND YEAR([report_date]) < YEAR(TODAY())
    THEN [recall_count] END)

// Recalls, the 3 years before that
SUM(IF YEAR([report_date]) >= YEAR(TODAY()) - 6 AND YEAR([report_date]) < YEAR(TODAY()) - 3
    THEN [recall_count] END)

// Change in recalls (3y vs prior 3y)
[Recalls, last 3 full years] - [Recalls, the 3 years before that]

// Root cause (LLM confidence band)
IF [root_cause_method] = "llm" AND [root_cause_confidence] < 0.6 THEN "Low confidence"
ELSEIF [root_cause_method] = "llm" THEN "LLM"
ELSE "Keyword fallback" END
```

## 4. Sheets

1. **KPI band:** total recalls, Class I share, injectable share, median days to close. Filter: report year.
2. **Root-cause bar:** root_cause_name by recalls, sorted, colored by root_cause_group. Filter: injectable only, Class I only.
3. **Trend:** report_month (from the monthly mart) by recalls, one line per root_cause_group; highlight the top 3 causes.
4. **What is rising:** bar of Change in recalls by root cause, diverging around zero.
5. **Repeat recallers:** top 15 firms by recalls, with Class I count as a label.
6. **Time to close:** box plot of days_to_termination by root cause.

## 5. Dashboard and story

- One dashboard, 1200 x 900: KPI band on top, root-cause bar and trend in the middle, rising causes and repeat recallers at the bottom.
- Title states the finding, not the topic (for example "Particulates and sterility drive most Class I injectable recalls"), filled in from `docs/findings.md`.
- A 3-point Tableau Story: (1) where recalls come from, (2) what is rising, (3) the recommendation.
- Publish to Tableau Public, then paste the URL into `dbt/models/exposures.yml` and the repo README.
