PYTHON ?= .venv/bin/python

.PHONY: setup test sources preflight counts

setup:
	python3.11 -m venv .venv
	$(PYTHON) -m pip install -r requirements.txt

test:
	$(PYTHON) -m pytest -q

sources:
	$(PYTHON) src/03_collect_economic_data.py

preflight:
	$(PYTHON) src/01_collect_counts.py preflight

counts:
	$(PYTHON) src/01_collect_counts.py counts

.PHONY: publications
publications:
	$(PYTHON) src/02_collect_publications.py

.PHONY: preflight-extension publications-extension
preflight-extension:
	$(PYTHON) src/01_collect_counts.py preflight-extension

publications-extension:
	$(PYTHON) src/02_collect_publications.py --extension

.PHONY: audit-counts supplementary-counts
audit-counts:
	$(PYTHON) src/collect_supplementary_counts.py --audit-only

supplementary-counts:
	$(PYTHON) src/collect_supplementary_counts.py

.PHONY: prepare-publications country-year phase2
prepare-publications:
	$(PYTHON) src/prepare_publications.py

country-year:
	$(PYTHON) src/build_country_year.py

phase2: prepare-publications
	$(MAKE) country-year

.PHONY: phase3
phase3:
	$(PYTHON) src/analyze_phase3.py

.PHONY: phase4 phase4-fractional
phase4:
	$(PYTHON) src/phase4_sensitivity.py
	$(PYTHON) src/phase4_cset_validation.py
	$(PYTHON) src/select_publisher_audit.py
	$(PYTHON) src/phase4_publisher_impact.py
	$(PYTHON) src/phase4_fractional_denominators.py --from-manifest

phase4-fractional:
	$(PYTHON) src/phase4_fractional_denominators.py

.PHONY: phase5
phase5:
	$(PYTHON) src/build_final_tables.py
	$(PYTHON) src/plot_final_figures.py
