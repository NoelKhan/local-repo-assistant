# Contributing to local-repo-assistant

Thanks for your interest! local-repo-assistant answers questions about local folders and
code repos, offline, with file:line citations (BM25 + a local model through Ollama).
Issues, ideas and pull requests are all welcome, from first-time contributors too.

## Getting started

You need: Python 3.9+. Optional: poppler (`pdftotext`) for PDFs, Ollama for written answers.

```bash
ci/run.sh --fast            # creates .venv with pytest and pyflakes
make demo                   # index the sample corpus and ask it a question
```

## Checks

CI runs locally, so you get the same results on your machine as the maintainer:

```bash
ci/run.sh --fast            # quick: static checks and unit tests
ci/run.sh                   # + e2e (real CLI on the sample corpus) + live (needs Ollama)
```

Please run the quick checks before opening a pull request, and add or update
tests for any behaviour you change.

## Good places to start

- the "Next" items in [ROADMAP.md](ROADMAP.md); each has a ready brief in `docs/prompts/`
- more retrieval test questions (`examples/eval/`), especially ones the tool gets wrong
- support for more file types (Jupyter notebooks, `.docx` via a converter)
- better chunking for languages other than Python and JS/TS

Issues labelled `good first issue` or `help wanted` are a good way in. If you
plan something bigger, open an issue first so we can agree on the approach.

## Pull requests

- Keep each pull request to one change, with a short description of what and why.
- Commit messages follow [Conventional Commits](https://www.conventionalcommits.org/),
  e.g. `feat: add notebook loader` or `fix: skip unreadable pdfs`.
- Keep it offline and dependency-free at runtime: no network calls except to Ollama on
  127.0.0.1, and only the Python standard library.
- If you change retrieval, include `make eval` before/after numbers in the PR.
- Test data must be synthetic: never commit private documents or real code you don't own.

How changes land: this repository is published from the maintainer's main
workspace. Accepted pull requests are applied there with your authorship kept,
then synced back here, so your PR may be closed as "merged upstream" instead of
merged with the button. Your commits and credit stay intact.

## Code of conduct

Be kind and constructive. See [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
