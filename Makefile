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
