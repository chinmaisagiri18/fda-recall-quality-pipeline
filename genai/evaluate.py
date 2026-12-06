"""Score the LLM and the keyword baseline against hand labels.

Reports accuracy and macro F1 for each method and the most common confusions,
and writes the numbers to docs/genai_evaluation.md for the README.
"""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

import pandas as pd


def macro_f1(y_true: pd.Series, y_pred: pd.Series) -> float:
    scores = []
    for c in sorted(set(y_true) | set(y_pred)):
        tp = ((y_true == c) & (y_pred == c)).sum()
        fp = ((y_true != c) & (y_pred == c)).sum()
        fn = ((y_true == c) & (y_pred != c)).sum()
        p = tp / (tp + fp) if tp + fp else 0.0
        r = tp / (tp + fn) if tp + fn else 0.0
        scores.append(2 * p * r / (p + r) if p + r else 0.0)
    return float(sum(scores) / len(scores)) if scores else 0.0


def evaluate(labels: pd.DataFrame, preds: pd.DataFrame) -> dict:
    """labels: reason_hash, true_root_cause. preds: reason_hash, method, root_cause_code."""
    labels = labels[labels.true_root_cause.fillna("").str.strip() != ""]
    out = {"n_labeled": len(labels)}
    for method, g in preds.groupby("method"):
        m = labels.merge(g[["reason_hash", "root_cause_code"]], on="reason_hash", how="inner")
        if m.empty:
            continue
        correct = m.true_root_cause == m.root_cause_code
        confusions = Counter(zip(m.true_root_cause[~correct], m.root_cause_code[~correct])).most_common(5)
        out[method] = {"n": len(m), "accuracy": round(correct.mean(), 3),
                       "macro_f1": round(macro_f1(m.true_root_cause, m.root_cause_code), 3),
                       "top_confusions": confusions}
    return out


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--db", required=True, help="DuckDB path holding raw.recall_reason_classifications")
    p.add_argument("--labels", default="genai/labels/hand_labeled_sample.csv")
    p.add_argument("--out", default="docs/genai_evaluation.md")
    args = p.parse_args()

    import duckdb
    with duckdb.connect(args.db, read_only=True) as con:
        preds = con.execute("select reason_hash, method, root_cause_code from raw.recall_reason_classifications").df()
    res = evaluate(pd.read_csv(args.labels), preds)

    lines = ["# LLM vs keyword baseline", "", f"Hand-labeled reasons: {res['n_labeled']}", "",
             "| Method | Rows scored | Accuracy | Macro F1 |", "| --- | --- | --- | --- |"]
    for m in ("llm", "keyword"):
        if m in res:
            lines.append(f"| {m} | {res[m]['n']} | {res[m]['accuracy']:.1%} | {res[m]['macro_f1']:.3f} |")
    for m in ("llm", "keyword"):
        if m in res and res[m]["top_confusions"]:
            lines += ["", f"Most common {m} mistakes (true -> predicted):", ""]
            lines += [f"- {t} -> {p}: {n}" for (t, p), n in res[m]["top_confusions"]]
    Path(args.out).write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
