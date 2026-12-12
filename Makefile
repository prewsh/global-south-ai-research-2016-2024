PYTHON ?= .venv/bin/python

.PHONY: setup test phase6 phase6-collect-baseline

setup:
	python3.11 -m venv .venv
	$(PYTHON) -m pip install -r requirements.txt

test:
	$(PYTHON) -m pytest -q

phase6:
	$(PYTHON) src/build_phase6_baseline.py

phase6-collect-baseline:
	$(PYTHON) src/build_phase6_baseline.py --collect

.PHONY: phase7 phase7-collect

phase7:
	$(PYTHON) src/collect_phase7_fields.py
	$(PYTHON) src/build_phase7_bibliometrics.py
	$(PYTHON) src/collect_phase7_sources.py

phase7-collect:
	$(PYTHON) src/collect_phase7_fields.py --collect
	$(PYTHON) src/build_phase7_bibliometrics.py --collect
	$(PYTHON) src/collect_phase7_sources.py --collect

.PHONY: phase8

phase8:
	$(PYTHON) src/build_phase8_panel.py

.PHONY: phase9

phase9:
	$(PYTHON) src/run_phase9_analysis.py

.PHONY: phase10

phase10:
	$(PYTHON) src/collect_phase10_coverage.py
	$(PYTHON) src/collect_phase10_index_dates.py
	$(PYTHON) src/run_phase10_validation.py
