"""Draw a stratified sample of distinct recall reasons for hand labeling.

The sample is stratified by the keyword baseline's guess so rare categories
are represented, then shuffled so the labeler cannot see that guess.
Fill the empty `true_root_cause` column with a code from taxonomy.yml.
"""
from __future__ import annotations

import argparse

import pandas as pd

from genai.keyword_baseline import classify
from genai.warehouse_io import Warehouse


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--db")
    p.add_argument("--n", type=int, default=200)
    p.add_argument("--out", default="genai/labels/hand_labeled_sample.csv")
    p.add_argument("--seed", type=int, default=42)
    args = p.parse_args()

    df = Warehouse(args.db).distinct_reasons()
    df["_kw"] = [classify(t)[0] for t in df.reason_for_recall]
    per_group = max(1, args.n // df["_kw"].nunique())
    sample = (df.groupby("_kw", group_keys=False)
                .apply(lambda g: g.sample(min(len(g), per_group), random_state=args.seed)))
    if len(sample) < args.n:
        rest = df.drop(sample.index)
        sample = pd.concat([sample, rest.sample(min(len(rest), args.n - len(sample)), random_state=args.seed)])
    sample = sample.sample(frac=1, random_state=args.seed)
    sample[["reason_hash", "reason_for_recall"]].assign(true_root_cause="").to_csv(args.out, index=False)
    print(f"Wrote {len(sample)} rows to {args.out}. Label the true_root_cause column, then run genai.evaluate.")


if __name__ == "__main__":
    main()
