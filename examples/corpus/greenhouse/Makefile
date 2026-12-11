install:
	python3 -m venv .venv && .venv/bin/pip install -e .
run:
	GH_DRY_RUN=$(DRY_RUN) .venv/bin/python -m greenhouse
test:
	.venv/bin/python -m pytest -q
