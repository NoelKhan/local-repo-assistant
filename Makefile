# Bytecode and pip caches stay inside the project (.data/).
export PYTHONPYCACHEPREFIX := $(CURDIR)/.data/pycache
export PIP_CACHE_DIR := $(CURDIR)/.data/pip-cache
CORPUS := examples/corpus/greenhouse

.PHONY: ci ci-fast test demo eval examples pdf serve clean
ci:          ## full local CI (live stage needs Ollama)
	ci/run.sh
ci-fast:     ## static checks and unit tests only
	ci/run.sh --fast
test:
	.venv/bin/python -m pytest -q -p no:cacheprovider
demo:        ## index the sample corpus and ask it a question (uses Ollama if running)
	bin/lra index $(CORPUS)
	bin/lra ask -C $(CORPUS) "At what temperature does the roof vent open, and when does it close again?"
eval:        ## retrieval hit rate on the bundled test sets
	bin/lra eval -C $(CORPUS) examples/eval/greenhouse.jsonl
	bin/lra eval -C . examples/eval/self.jsonl
examples:    ## re-record examples/qa/*.md with real Ollama answers
	bin/lra index $(CORPUS) >/dev/null
	.venv/bin/python scripts/record_examples.py mistral qwen
pdf:         ## rebuild the sample PDF manual
	python3 scripts/make_sample_pdf.py $(CORPUS)/manual/hardware-manual.pdf
serve:       ## tiny web page for the sample corpus on http://127.0.0.1:8765
	bin/lra serve -C $(CORPUS)
clean:
	rm -rf .data .lra $(CORPUS)/.lra
