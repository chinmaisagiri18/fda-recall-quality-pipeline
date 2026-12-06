"""Turn a nested openFDA enforcement record into one flat row.

Both warehouses (DuckDB for local dev, Snowflake in production) load the same
flat newline-delimited JSON, so the dbt models stay identical across targets.
Dates stay as raw YYYYMMDD strings: parsing is done in dbt, where failures are
tested instead of silently dropped.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from typing import Iterable

SCALAR_FIELDS = [
    "recall_number", "event_id", "status", "classification", "product_type",
    "recalling_firm", "address_1", "city", "state", "postal_code", "country",
    "product_description", "product_quantity", "code_info", "reason_for_recall",
    "distribution_pattern", "voluntary_mandated", "initial_firm_notification",
    "recall_initiation_date", "center_classification_date", "termination_date",
    "report_date",
]
OPENFDA_LIST_FIELDS = ["brand_name", "generic_name", "manufacturer_name", "route",
                       "product_type", "application_number"]


def _clean(value):
    if value is None:
        return None
    value = str(value).strip()
    return value or None


def normalize_reason(text: str | None) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip().lower()


def reason_hash(text: str | None) -> str:
    """Key for a recall reason. Many recalls share identical wording, so the
    LLM classifies each distinct reason once and dbt joins back on this hash."""
    return hashlib.md5(normalize_reason(text).encode()).hexdigest()


def flatten(record: dict, loaded_at: str | None = None, source: str = "openfda_api") -> dict:
    row = {f: _clean(record.get(f)) for f in SCALAR_FIELDS}
    openfda = record.get("openfda") or {}
    for f in OPENFDA_LIST_FIELDS:
        values = openfda.get(f) or []
        row[f"openfda_{f}"] = "|".join(sorted({str(v).strip() for v in values if v})) or None
    row["reason_hash"] = reason_hash(row["reason_for_recall"])
    # Hash of the business content: lets the warehouse skip rows that did not change.
    content = json.dumps({k: row[k] for k in sorted(row)}, sort_keys=True)
    row["record_hash"] = hashlib.md5(content.encode()).hexdigest()
    row["_source"] = source
    row["_loaded_at"] = loaded_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return row


def to_ndjson(records: Iterable[dict], loaded_at: str | None = None) -> str:
    return "".join(json.dumps(flatten(r, loaded_at)) + "\n" for r in records)
