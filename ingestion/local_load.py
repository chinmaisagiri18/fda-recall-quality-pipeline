"""Local development loader: openFDA (or a fixture file) -> NDJSON -> DuckDB.

Usage:
    python -m ingestion.local_load --backfill              # full history from the API
    python -m ingestion.local_load --since 2026-01-01      # incremental window
    python -m ingestion.local_load --fixture tests/fixtures/sample_enforcement.json
"""
from __future__ import annotations

import argparse
import json
import logging
from datetime import date, datetime, timezone
from pathlib import Path

import duckdb

from ingestion.flatten import to_ndjson
from ingestion.openfda_client import OpenFDAClient

RAW_DIR = Path("data/raw")
DB_PATH = Path("data/recalls.duckdb")

def write_batch(ndjson: str, label: str) -> Path:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    path = RAW_DIR / f"drug_enforcement_{label}_{stamp}.ndjson"
    path.write_text(ndjson)
    return path


def load_into_duckdb(path: Path, db_path: Path = DB_PATH) -> int:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path))
    con.execute("create schema if not exists raw")
    exists = con.execute(
        "select count(*) from information_schema.tables where table_schema='raw' and table_name='drug_enforcement'"
    ).fetchone()[0]
    reader = f"read_json('{path.as_posix()}', format='newline_delimited', columns={_columns()})"
    if not exists:
        con.execute(f"create table raw.drug_enforcement as select * from {reader}")
    else:
        con.execute(f"insert into raw.drug_enforcement by name select * from {reader}")
    n = con.execute(f"select count(*) from {reader}").fetchone()[0]
    con.close()
    return n


def _columns() -> str:
    # Every raw column is VARCHAR: typing happens in dbt staging, where it is tested.
    from ingestion.flatten import OPENFDA_LIST_FIELDS, SCALAR_FIELDS
    cols = SCALAR_FIELDS + [f"openfda_{f}" for f in OPENFDA_LIST_FIELDS] + ["reason_hash", "record_hash", "_source", "_loaded_at"]
    return "{" + ", ".join(f"'{c}': 'VARCHAR'" for c in cols) + "}"


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    p = argparse.ArgumentParser()
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--backfill", action="store_true")
    g.add_argument("--since", type=date.fromisoformat)
    g.add_argument("--fixture", type=Path)
    p.add_argument("--first-year", type=int, default=2012)  # openFDA drug enforcement starts June 2012
    args = p.parse_args()

    if args.fixture:
        records = json.loads(args.fixture.read_text())["results"]
        label = "fixture"
    else:
        client = OpenFDAClient()
        if args.backfill:
            records = list(client.backfill(first_year=args.first_year))
            label = "backfill"
        else:
            records = list(client.reports_between(args.since, date.today())) + list(client.ongoing())
            label = "incremental"
    path = write_batch(to_ndjson(records), label)
    n = load_into_duckdb(path)
    logging.info("Loaded %s rows from %s", n, path)


if __name__ == "__main__":
    main()
