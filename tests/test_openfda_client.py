from datetime import date

from ingestion.openfda_client import OpenFDAClient


class FakeResponse:
    def __init__(self, status, payload=None):
        self.status_code, self._payload = status, payload

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(self.status_code)


class FakeSession:
    """Serves 2,500 fake records in pages, after one 429."""
    def __init__(self, total=2500):
        self.total, self.calls, self.throttled = total, [], False

    def get(self, url, params, timeout):
        self.calls.append(params)
        if not self.throttled:
            self.throttled = True
            return FakeResponse(429)
        skip, limit = params["skip"], params["limit"]
        n = max(0, min(limit, self.total - skip))
        return FakeResponse(200, {"meta": {"results": {"total": self.total}},
                                  "results": [{"recall_number": f"D-{skip + i}"} for i in range(n)]})


def test_pages_until_total_and_retries_throttling(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)
    session = FakeSession()
    rows = list(OpenFDAClient(session=session).reports_between(date(2024, 1, 1), date(2024, 12, 31)))
    assert len(rows) == 2500
    assert len({r["recall_number"] for r in rows}) == 2500
    assert session.calls[-1]["skip"] == 2000
    assert session.calls[0]["search"] == "report_date:[20240101 TO 20241231]"


def test_empty_window_returns_nothing(monkeypatch):
    class NotFound:
        def get(self, *a, **k):
            return FakeResponse(404)
    assert list(OpenFDAClient(session=NotFound()).search("x")) == []
