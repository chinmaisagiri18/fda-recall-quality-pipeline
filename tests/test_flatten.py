from ingestion.flatten import flatten, reason_hash


def test_flatten_joins_openfda_lists_and_hashes():
    rec = {"recall_number": "D-1-2024", "reason_for_recall": "  Presence of  Particulate Matter ",
           "report_date": "20240105", "openfda": {"route": ["INTRAVENOUS", "INTRAMUSCULAR", "INTRAVENOUS"]}}
    row = flatten(rec, loaded_at="2024-01-06T00:00:00Z")
    assert row["openfda_route"] == "INTRAMUSCULAR|INTRAVENOUS"
    assert row["openfda_brand_name"] is None
    assert row["reason_for_recall"] == "Presence of  Particulate Matter"
    assert row["reason_hash"] == reason_hash("presence of particulate matter")
    assert row["_loaded_at"] == "2024-01-06T00:00:00Z"


def test_record_hash_changes_only_when_content_changes():
    a = flatten({"recall_number": "D-1", "status": "Ongoing"}, loaded_at="t1")
    b = flatten({"recall_number": "D-1", "status": "Ongoing"}, loaded_at="t2")
    c = flatten({"recall_number": "D-1", "status": "Terminated"}, loaded_at="t1")
    assert a["record_hash"] == b["record_hash"] != c["record_hash"]
