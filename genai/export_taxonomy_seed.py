"""Write genai/taxonomy.yml to the dbt seed so both always agree (run in CI)."""
import csv
from pathlib import Path

import yaml

cats = yaml.safe_load((Path(__file__).parent / "taxonomy.yml").read_text())["categories"]
out = Path(__file__).parents[1] / "dbt/seeds/root_cause_taxonomy.csv"
with out.open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["root_cause_code", "root_cause_name", "root_cause_group", "definition", "sort_order"])
    for i, c in enumerate(cats, 1):
        w.writerow([c["code"], c["name"], c["group"], c["definition"], i])
print(f"Wrote {len(cats)} categories to {out}")
