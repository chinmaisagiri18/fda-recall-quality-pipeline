"""AWS Lambda: weekly incremental pull from openFDA into S3 (bronze layer).

Triggered by an EventBridge schedule (see ../template.yaml). Each run writes
one NDJSON file partitioned by load date, plus a small manifest with the row
count that the Snowflake load step reconciles against.

Watermark: the newest report_date already landed is stored in SSM Parameter
Store, so re-runs are idempotent and a missed week is caught up automatically.
"""
from __future__ import annotations

import json
import os
from datetime import date, datetime, timedelta, timezone

import boto3

from ingestion.flatten import to_ndjson
from ingestion.openfda_client import OpenFDAClient

s3 = boto3.client("s3")
ssm = boto3.client("ssm")

BUCKET = os.environ["RAW_BUCKET"]
PREFIX = os.environ.get("RAW_PREFIX", "openfda/drug_enforcement")
WATERMARK_PARAM = os.environ.get("WATERMARK_PARAM", "/fda-recalls/last_report_date")
LOOKBACK_DAYS = int(os.environ.get("LOOKBACK_DAYS", "14"))


def _get_watermark() -> date:
    try:
        value = ssm.get_parameter(Name=WATERMARK_PARAM)["Parameter"]["Value"]
        return date.fromisoformat(value)
    except ssm.exceptions.ParameterNotFound:
        return date(2012, 1, 1)  # openFDA drug enforcement data starts June 2012


def lambda_handler(event, context):
    client = OpenFDAClient(api_key=os.environ.get("OPENFDA_API_KEY"))
    # Re-read a short lookback window: FDA sometimes posts reports late.
    start = _get_watermark() - timedelta(days=LOOKBACK_DAYS)
    today = date.today()

    new_reports = list(client.reports_between(start, today))
    ongoing = list(client.ongoing())  # captures Ongoing -> Terminated transitions
    records = {r["recall_number"]: r for r in new_reports + ongoing}.values()

    loaded_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    body = to_ndjson(records, loaded_at)
    key = f"{PREFIX}/load_date={today:%Y-%m-%d}/drug_enforcement_{loaded_at.replace(':', '')}.ndjson"
    s3.put_object(Bucket=BUCKET, Key=key, Body=body.encode(), ContentType="application/x-ndjson")

    manifest = {"key": key, "rows": len(records), "new_reports": len(new_reports),
                "ongoing_refreshed": len(ongoing), "window_start": str(start), "loaded_at": loaded_at}
    s3.put_object(Bucket=BUCKET, Key=key.replace(".ndjson", ".manifest.json"),
                  Body=json.dumps(manifest).encode(), ContentType="application/json")

    if new_reports:
        newest = max(r["report_date"] for r in new_reports)
        ssm.put_parameter(Name=WATERMARK_PARAM, Value=f"{newest[:4]}-{newest[4:6]}-{newest[6:]}",
                          Type="String", Overwrite=True)
    return manifest
