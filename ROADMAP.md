# Roadmap

Each item is meant to be one pull request. Items marked with a prompt have a
ready-to-paste brief in [`docs/prompts/`](docs/prompts/).

## Now (0.1, shipped)

- Index any folder: code, Markdown, config, PDF (via `pdftotext`, cited per page).
- `.gitignore` / `.lraignore` support, vendored and build folders skipped.
- Incremental re-indexing (size + mtime, then sha1), automatic in `ask`.
- BM25 over identifier-aware tokens; optional Ollama embeddings fused by reciprocal rank.
- Answers through Ollama (`mistral:7b-instruct` default, `qwen` alias for Qwen2.5-1.5B),
  `[n]` citations mapped to `path:line`, invalid citations dropped, one retry on
  citation-only replies, passage fallback without a model.
- `index`, `ask`, `chat`, `search`, `eval`, `serve` commands; one-page local web UI.
- Retrieval test sets with hit@k and MRR, gated in CI; local CI with e2e and live stages.

## Next

1. **Down-rank tests and docs for code questions**: a path prior so `tests/`, fixtures and
   prose docs lose to the source they describe unless the question asks about tests or docs.
   Target: hit@1 on `examples/eval/self.jsonl` from 0.33 to at least 0.6.
   ([prompt](docs/prompts/01-path-priors.md))
2. **Citation grounding check**: after answering, verify each cited source shares
   key terms with the sentence that cites it; flag or re-cite weak ones.
   ([prompt](docs/prompts/02-citation-grounding.md))
3. **Streaming answers** in `ask` and `chat` (Ollama `stream: true`) so the first words
   show in under a second. ([prompt](docs/prompts/03-streaming.md))
4. **Answer-quality eval**: a small set of question / required-facts pairs scored against
   real model answers, reported per model (mistral vs qwen).
   ([prompt](docs/prompts/04-answer-eval.md))
5. **Embedding batching and weighted fusion**: hybrid vs BM25 is now measured (README,
   2026-12-11): hybrid wins on this repo (hit@1 0.33 to 0.56) but loses a little on the
   sample corpus (0.89 to 0.82). Try weighted fusion so it wins on both, and add an
   `--embed-batch` option.
   ([prompt](docs/prompts/05-embedding-benchmark.md))
6. **Symbol-aware chunks for Python and JS/TS**: cut at function and class ends using
   `ast` for Python and a brace matcher for JS/TS, and store the symbol name so answers
   can cite `rules.py:vent_state`. ([prompt](docs/prompts/06-symbol-chunks.md))
7. **Multiple roots in one index** (`lra index ~/a ~/b --name work`), with citations
   prefixed by the root name. ([prompt](docs/prompts/07-multi-root.md))

## Later

- On-disk inverted index (SQLite FTS5 or a postings table) so very large repos don't
  load every chunk per query.
- File watcher (`lra watch`) that re-indexes on save.
- OCR for scanned PDFs (Tesseract when installed), with the same per-page citations.
- `git log` and blame awareness: "who changed the retry logic and why?"
- Editor integration: a VS Code command that asks about the open workspace.
- An MCP server mode so other local agents can query the index.
- Re-ranking the top 20 with a small cross-encoder or the chat model itself.
