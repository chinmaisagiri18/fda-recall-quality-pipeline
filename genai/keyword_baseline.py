"""Rule-based root-cause tagger. It is the baseline the LLM has to beat, and the
fallback dbt uses for any reason the LLM has not classified yet."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yaml

from genai.warehouse_io import Warehouse
from ingestion.flatten import normalize_reason

TAXONOMY = yaml.safe_load((Path(__file__).parent / "taxonomy.yml").read_text())["categories"]


def classify(text: str | None) -> tuple[str, float]:
    """Return (code, score). Score = share of keyword hits won by the top code."""
    t = normalize_reason(text)
    hits = {c["code"]: sum(t.count(k) for k in c["keywords"]) for c in TAXONOMY if c["keywords"]}
    total = sum(hits.values())
    if total == 0:
        return "OTHER", 0.0
    # Ties are broken by taxonomy order, which lists more specific causes first.
    best = max(hits, key=lambda c: hits[c])
    return best, round(hits[best] / total, 3)


def run(wh: Warehouse) -> pd.DataFrame:
    reasons = wh.distinct_reasons()
    done = wh.already_classified("keyword")
    reasons = reasons[~reasons.reason_hash.isin(done)]
    if reasons.empty:
        return reasons
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    results = [classify(t) for t in reasons.reason_for_recall]
    out = reasons.assign(root_cause_code=[c for c, _ in results], confidence=[s for _, s in results],
                         method="keyword", model="rules-v1", classified_at=now)
    wh.write_classifications(out)
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--db", help="DuckDB path; omit to use Snowflake (SNOWFLAKE_* env vars)")
    args = p.parse_args()
    out = run(Warehouse(args.db))
    print(f"Keyword-tagged {len(out)} distinct reasons")
