import pandas as pd

from genai.evaluate import evaluate, macro_f1
from genai.keyword_baseline import classify


def test_keyword_baseline_prefers_specific_cause():
    assert classify("Presence of Particulate Matter: glass particles in vials")[0] == "PARTICULATE"
    assert classify("Failed Impurities/Degradation Specifications: NDMA above limit")[0] == "IMPURITY"
    assert classify("Lack of Assurance of Sterility")[0] == "STERILITY"
    assert classify("Discoloration")[0] == "OTHER"


def test_macro_f1_perfect_and_wrong():
    y = pd.Series(["A", "B", "A"])
    assert macro_f1(y, y) == 1.0
    assert macro_f1(y, pd.Series(["B", "A", "B"])) == 0.0


def test_evaluate_scores_each_method_and_skips_unlabeled():
    labels = pd.DataFrame({"reason_hash": ["h1", "h2", "h3"], "true_root_cause": ["STERILITY", "LABELING", ""]})
    preds = pd.DataFrame({
        "reason_hash": ["h1", "h2", "h3", "h1", "h2"],
        "method": ["llm", "llm", "llm", "keyword", "keyword"],
        "root_cause_code": ["STERILITY", "LABELING", "OTHER", "STERILITY", "CGMP"],
    })
    res = evaluate(labels, preds)
    assert res["n_labeled"] == 2
    assert res["llm"]["accuracy"] == 1.0
    assert res["keyword"]["accuracy"] == 0.5
    assert res["keyword"]["top_confusions"] == [(("LABELING", "CGMP"), 1)]
