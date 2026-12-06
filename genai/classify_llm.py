"""Classify each distinct recall reason into the root-cause taxonomy with Claude.

- Classifies distinct reason texts only (many recalls share wording), in
  batches of 25 per request, and skips reasons already classified.
- Structured outputs guarantee a valid category code for every input.
- Results go to raw.recall_reason_classifications with method='llm'; dbt
  prefers them over the keyword baseline.

Auth: `ant auth login` (Claude Console sign-in) or set ANTHROPIC_API_KEY.
Cost: run `--dry-run` first; it prints the number of requests before any call.

Usage:
    python -m genai.classify_llm --db data/recalls.duckdb --limit 300   # try a slice first
    python -m genai.classify_llm --db data/recalls.duckdb               # everything left
    python -m genai.classify_llm                                        # Snowflake (SNOWFLAKE_* env vars)
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path

import anthropic
import pandas as pd
import yaml
from pydantic import BaseModel, Field

from genai.warehouse_io import Warehouse

TAXONOMY = yaml.safe_load((Path(__file__).parent / "taxonomy.yml").read_text())["categories"]
DEFAULT_MODEL = "claude-opus-5-5"
BATCH = 25

RootCause = Enum("RootCause", {c["code"]: c["code"] for c in TAXONOMY}, type=str)


class Item(BaseModel):
    id: int = Field(description="The id given for the reason")
    root_cause_code: RootCause
    confidence: float = Field(ge=0, le=1, description="How sure you are, 0 to 1")


class BatchResult(BaseModel):
    items: list[Item]


SYSTEM = (
    "You are a pharmaceutical quality assurance analyst. You read the 'reason for recall' text "
    "from FDA drug enforcement reports and assign the single most specific root-cause category.\n\n"
    "Categories:\n"
    + "\n".join(f"- {c['code']}: {c['definition']}" for c in TAXONOMY)
    + "\n\nRules: prefer the specific failure over CGMP when the text names one (for example "
    "'CGMP deviations: presence of particulate matter' is PARTICULATE). Use OTHER only when no "
    "category fits. Return exactly one item per id."
)


def classify_batch(client: anthropic.Anthropic, model: str, batch: pd.DataFrame) -> list[Item]:
    listing = "\n".join(f"{i}. {t}" for i, t in zip(range(len(batch)), batch.reason_for_recall))
    response = client.messages.parse(
        model=model,
        max_tokens=4000,
        output_config={"effort": "low"},
        system=SYSTEM,
        messages=[{"role": "user", "content": f"Classify these recall reasons:\n\n{listing}"}],
        output_format=BatchResult,
    )
    if response.stop_reason == "refusal":
        raise RuntimeError("Model declined this batch; inspect it and rerun.")
    items = response.parsed_output.items
    got = {it.id for it in items}
    missing = set(range(len(batch))) - got
    if missing:
        raise RuntimeError(f"Missing ids in response: {sorted(missing)}")
    return items


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--db", help="DuckDB path; omit to use Snowflake")
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--limit", type=int, help="Classify at most this many distinct reasons")
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()

    wh = Warehouse(args.db)
    reasons = wh.distinct_reasons()
    reasons = reasons[~reasons.reason_hash.isin(wh.already_classified("llm"))]
    # Most frequent wording first, so a partial run covers the most recalls.
    reasons = reasons.sort_values("n_recalls", ascending=False)
    if args.limit:
        reasons = reasons.head(args.limit)
    n_requests = -(-len(reasons) // BATCH)
    print(f"{len(reasons)} distinct reasons to classify in {n_requests} requests with {args.model}")
    if args.dry_run or reasons.empty:
        return

    client = anthropic.Anthropic()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for start in range(0, len(reasons), BATCH):
        batch = reasons.iloc[start:start + BATCH].reset_index(drop=True)
        items = classify_batch(client, args.model, batch)
        by_id = {it.id: it for it in items}
        out = batch.assign(
            root_cause_code=[by_id[i].root_cause_code.value for i in range(len(batch))],
            confidence=[by_id[i].confidence for i in range(len(batch))],
            method="llm", model=args.model, classified_at=now,
        )
        wh.write_classifications(out)  # written per batch, so a crash loses at most one batch
        print(f"  {start + len(batch)}/{len(reasons)}")


if __name__ == "__main__":
    main()
