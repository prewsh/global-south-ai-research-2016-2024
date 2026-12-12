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
