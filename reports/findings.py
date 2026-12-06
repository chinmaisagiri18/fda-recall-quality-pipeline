"""Run the dbt analyses against the local DuckDB warehouse and write docs/findings.md.

Run after `dbt build` on real data:
    cd dbt && dbt compile -s "resource_type:analysis" && cd .. && python -m reports.findings
"""
from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

import duckdb

COMPILED = Path("dbt/target/compiled/fda_recalls/analyses")
QUESTIONS = [
    ("root_cause_share_class1_injectables", "Which root causes drive Class I injectable recalls?"),
    ("root_cause_trend_injectables", "Which injectable root causes are rising (last 3 full years vs the 3 before)?"),
    ("time_to_close_by_root_cause", "How long do recalls stay open, by root cause?"),
    ("repeat_recallers", "How concentrated are recalls among repeat firms?"),
]


def md_table(df, max_rows=12) -> str:
    df = df.head(max_rows)
    head = "| " + " | ".join(df.columns) + " |\n| " + " | ".join("---" for _ in df.columns) + " |\n"
    def fmt(v):
        if v is None or (isinstance(v, float) and v != v):  # None or NaN
            return "n/a"
        return str(v)
    body = "".join("| " + " | ".join(fmt(v) for v in row) + " |\n" for row in df.itertuples(index=False))
    return head + body


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--db", default="data/recalls.duckdb")
    p.add_argument("--out", default="docs/findings.md")
    args = p.parse_args()

    con = duckdb.connect(args.db, read_only=True)
    n, first, last = con.execute(
        "select count(*), min(report_date), max(report_date) from marts.fct_recall_event").fetchone()
    methods = con.execute(
        "select root_cause_method, count(*) from marts.fct_recall_event group by 1 order by 2 desc").fetchall()

    parts = [f"# Findings (generated {date.today()})", "",
             f"Data: {n:,} FDA drug recalls reported {first} to {last}. "
             f"Root-cause method: " + ", ".join(f"{m} {c:,}" for m, c in methods) + ".", ""]
    for name, question in QUESTIONS:
        sql = (COMPILED / f"{name}.sql").read_text()
        parts += [f"## {question}", "", md_table(con.execute(sql).df()), ""]
    Path(args.out).write_text("\n".join(parts))
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
