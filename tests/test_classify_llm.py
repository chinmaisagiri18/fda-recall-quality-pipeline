"""The LLM call is mocked: this checks request shape and id handling, not model quality."""
from types import SimpleNamespace

import pandas as pd
import pytest

from genai import classify_llm as cl


class FakeMessages:
    def __init__(self, items):
        self.items, self.kwargs = items, None

    def parse(self, **kwargs):
        self.kwargs = kwargs
        return SimpleNamespace(stop_reason="end_turn", parsed_output=cl.BatchResult(items=self.items))


def test_classify_batch_sends_taxonomy_and_maps_ids():
    batch = pd.DataFrame({"reason_for_recall": ["glass particles", "wrong label"]})
    fake = FakeMessages([cl.Item(id=0, root_cause_code="PARTICULATE", confidence=0.9),
                         cl.Item(id=1, root_cause_code="LABELING", confidence=0.8)])
    items = cl.classify_batch(SimpleNamespace(messages=fake), "claude-opus-5-5", batch)
    assert [i.root_cause_code.value for i in items] == ["PARTICULATE", "LABELING"]
    assert "STERILITY" in fake.kwargs["system"]
    assert "0. glass particles" in fake.kwargs["messages"][0]["content"]
    assert fake.kwargs["output_format"] is cl.BatchResult


def test_classify_batch_rejects_missing_ids():
    batch = pd.DataFrame({"reason_for_recall": ["a", "b"]})
    fake = FakeMessages([cl.Item(id=0, root_cause_code="OTHER", confidence=0.2)])
    with pytest.raises(RuntimeError, match="Missing ids"):
        cl.classify_batch(SimpleNamespace(messages=fake), "m", batch)
