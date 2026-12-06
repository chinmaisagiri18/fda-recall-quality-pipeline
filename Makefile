.PHONY: setup fixture-load backfill dbt-build test ci package-lambda findings docs

export DBT_PROFILES_DIR ?= $(CURDIR)/dbt
export DO_NOT_TRACK ?= 1

setup:
	python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt

# Local run on the small synthetic fixture (what CI runs)
fixture-load:
	rm -f data/recalls.duckdb
	python -m ingestion.local_load --fixture tests/fixtures/sample_enforcement.json
	python -m genai.keyword_baseline --db data/recalls.duckdb

# Full local run on real data
backfill:
	python -m ingestion.local_load --backfill
	python -m genai.keyword_baseline --db data/recalls.duckdb

dbt-build:
	cd dbt && dbt seed && dbt build && dbt snapshot

test:
	pytest -q

ci: test fixture-load dbt-build

findings:
	cd dbt && dbt compile -s "resource_type:analysis" -q
	python -m reports.findings --db data/recalls.duckdb --out docs/findings.md

docs:
	cd dbt && dbt docs generate && dbt docs serve

package-lambda:
	rm -rf build/lambda && mkdir -p build/lambda
	cp -r ingestion build/lambda/
	echo "requests>=2.32" > build/lambda/requirements.txt
