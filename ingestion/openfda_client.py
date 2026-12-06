"""Client for the openFDA drug enforcement (recall) endpoint.

openFDA returns at most 1,000 records per request and refuses `skip` values
above 25,000, so a full backfill is split into report_date windows (one per
year) and each window is paged with `skip`.

Docs: https://open.fda.gov/apis/drug/enforcement/
"""
from __future__ import annotations

import logging
import os
import time
from datetime import date
from typing import Iterator

import requests

BASE_URL = "https://api.fda.gov/drug/enforcement.json"
PAGE_SIZE = 1000
MAX_SKIP = 25_000

log = logging.getLogger(__name__)


class OpenFDAClient:
    def __init__(self, api_key: str | None = None, session: requests.Session | None = None,
                 max_retries: int = 5, pause_s: float = 0.3):
        # An API key is optional; without one openFDA allows 1,000 requests/day.
        self.api_key = api_key or os.getenv("OPENFDA_API_KEY")
        self.session = session or requests.Session()
        self.max_retries = max_retries
        self.pause_s = pause_s

    def _get(self, params: dict) -> dict:
        if self.api_key:
            params = {**params, "api_key": self.api_key}
        for attempt in range(1, self.max_retries + 1):
            resp = self.session.get(BASE_URL, params=params, timeout=60)
            if resp.status_code == 404:
                # openFDA answers 404 "No matches found" for an empty window.
                return {"meta": {"results": {"total": 0}}, "results": []}
            if resp.status_code in (429, 500, 502, 503, 504):
                wait = 2 ** attempt
                log.warning("openFDA %s, retrying in %ss", resp.status_code, wait)
                time.sleep(wait)
                continue
            resp.raise_for_status()
            return resp.json()
        raise RuntimeError(f"openFDA request failed after {self.max_retries} retries: {params}")

    def search(self, query: str) -> Iterator[dict]:
        """Yield every record matching an openFDA search expression."""
        skip = 0
        while True:
            payload = self._get({"search": query, "limit": PAGE_SIZE, "skip": skip,
                                 "sort": "report_date:asc"})
            results = payload.get("results", [])
            yield from results
            total = payload["meta"]["results"]["total"]
            skip += len(results)
            if not results or skip >= total:
                break
            if skip > MAX_SKIP:
                raise ValueError(f"Window '{query}' has {total} rows; narrow it below {MAX_SKIP}.")
            time.sleep(self.pause_s)

    def reports_between(self, start: date, end: date) -> Iterator[dict]:
        q = f"report_date:[{start:%Y%m%d} TO {end:%Y%m%d}]"
        yield from self.search(q)

    def backfill(self, first_year: int = 2012, last_year: int | None = None) -> Iterator[dict]:
        last_year = last_year or date.today().year
        for year in range(first_year, last_year + 1):
            log.info("Backfilling report year %s", year)
            yield from self.reports_between(date(year, 1, 1), date(year, 12, 31))

    def ongoing(self) -> Iterator[dict]:
        """Recalls still open. Re-pulled weekly so status changes are captured."""
        yield from self.search('status:"Ongoing"')
