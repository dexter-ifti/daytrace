export PYTHONPATH := $(CURDIR)/src:$(PYTHONPATH)
.PHONY: check fmt test
fmt:
	ruff format src tests scripts
	ruff check --fix src tests scripts
test:
	python -m pytest -q
check:
	ruff format --check src tests scripts
	ruff check src tests scripts
	mypy src
	$(MAKE) test

.PHONY: rpm packages benchmark
rpm:
	bash scripts/rpm.sh
packages:
	bash scripts/packages.sh
benchmark:
	python scripts/benchmark.py
	python scripts/ui_benchmark.py

.PHONY: coverage
coverage:
	python -m coverage erase
	python -m coverage run -m pytest -q
	python -m coverage combine
	python -m coverage report -m
