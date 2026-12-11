# local-repo-assistant

Ask questions about **any local folder or code repo** and get answers with
`file:line` citations, fully offline. It indexes code, Markdown, config files and
PDFs, ranks passages with BM25 (plus optional local embeddings), and answers
through a local model in [Ollama](https://ollama.com). Nothing leaves your machine.

```text
$ bin/lra ask -C examples/corpus/greenhouse "At what temperature does the roof vent open, and when does it close again?"
index: 0 added, 0 updated, 14 unchanged, 0 removed; 25 chunks
The roof vent opens at a temperature of 29.0 degrees Celsius [1]. It closes again once the air is 1.5 degrees Celsius below that temperature [1].

Sources:
  [1] src/greenhouse/rules.py:1-24
```

- **Any folder**: point it at a repo, a docs folder or a pile of PDFs. It respects
  `.gitignore`, skips `node_modules`, `.venv`, build output and lock files.
- **Citations you can check**: every answer cites `path:start-end` (or `file.pdf:pN`).
  Citations to sources that don't exist are dropped and reported.
- **Incremental**: re-indexing only re-reads files whose size or mtime changed, and
  only re-chunks them if the content hash changed. `ask` does this automatically.
- **No new model needed**: BM25 works with nothing but Python. Embeddings from an
  Ollama embedding model (for example `nomic-embed-text`) are an opt-in extra.
- **Standard library only**: Python 3.9+, no pip dependencies at runtime.
  `pdftotext` (poppler) is used for PDFs when it is installed.
- **Measured**: a bundled retrieval test set reports hit@k and MRR, and CI fails if
  the hit rate drops.

## Quick start

```bash
git clone https://github.com/NoelKhan/local-repo-assistant && cd local-repo-assistant
make demo                                   # index the sample corpus and ask it one question
bin/lra index ~/code/my-project             # index your own repo
bin/lra ask -C ~/code/my-project "where is the retry logic?"
bin/lra chat -C ~/code/my-project           # follow-up questions with short memory
```

`make demo` uses Ollama when it is running. Without it (or with `--no-llm`) you
get the best passages instead of a written answer, which already answers most
"where is X?" questions.

Models: `mistral:7b-instruct` is the default. Pick another with `-m`:

```bash
bin/lra ask -C . -m qwen "how are chunks cut?"      # hf.co/bartowski/Qwen2.5-1.5B-Instruct-GGUF:Q4_K_M
bin/lra ask -C . -m llama3.1:8b "..."               # any model you have pulled
export LRA_MODEL=qwen                               # or set a default
```

To install it as a command instead of using `bin/lra`: `pip install .` gives you `lra`.

## Commands

| command                        | what it does                                                                  |
| ------------------------------ | ----------------------------------------------------------------------------- |
| `lra index [PATH]`             | build or update the index (`--reset`, `--embed-model M`, `--lexical-only`)    |
| `lra ask -C PATH "question"`   | answer one question (`-m MODEL`, `-k 5`, `--no-llm`, `--json`, `--no-update`) |
| `lra chat -C PATH`             | interactive questions; remembers the last two exchanges                       |
| `lra search -C PATH "query"`   | ranked passages with scores, no model                                         |
| `lra eval -C PATH cases.jsonl` | retrieval hit@1/3/k and MRR (`--min-hit 0.9` to gate CI)                      |
| `lra serve -C PATH`            | tiny local web page on <http://127.0.0.1:8765>                                |

The index lives in `PATH/.lra/index.sqlite` (that folder git-ignores itself).
Use `--index FILE` to keep it somewhere else. Add a `.lraignore` (same syntax as
`.gitignore`) to leave more files out.

## Examples

Everything in [`examples/`](examples/) is synthetic and made for this repo:

- [`examples/corpus/greenhouse/`](examples/corpus/greenhouse/): a small fake
  greenhouse-controller project with Python, TypeScript, a systemd unit, a runbook, an ADR
  and a 3-page PDF hardware manual.
- [`examples/qa/mistral.md`](examples/qa/mistral.md) and [`examples/qa/qwen.md`](examples/qa/qwen.md):
  seven worked questions each, with real model output pasted verbatim, mistakes included.
- [`examples/eval/`](examples/eval/): retrieval test sets for the corpus and for this repo.
- [`examples/README.md`](examples/README.md): a walk-through of every command on the sample.

Passages only, no model (`--no-llm`):

```text
$ bin/lra search -C examples/corpus/greenhouse "which GPIO pin is the vent relay on"
1. manual/hardware-manual.pdf:p1            11.732  greenhouse-controller hardware manual
2. manual/hardware-manual.pdf:p3            3.881  Troubleshooting
...
```

Questions the files can't answer get a plain "not found" instead of a guess:

```text
$ bin/lra ask -C examples/corpus/greenhouse -m qwen "Does the controller support MQTT?"
I could not find that in the indexed files.
```

## Retrieval quality

`make eval` runs both bundled test sets with BM25 only (no embeddings). The hybrid rows
add `nomic-embed-text` embeddings fused by reciprocal rank (measured 2026-12-11):

| test set                                                    | retrieval | questions | hit@1 | hit@3 | hit@5 | MRR  |
| ----------------------------------------------------------- | --------- | --------- | ----- | ----- | ----- | ---- |
| greenhouse sample corpus (`examples/eval/greenhouse.jsonl`) | BM25      | 28        | 0.89  | 1.00  | 1.00  | 0.95 |
| greenhouse sample corpus                                    | hybrid    | 28        | 0.82  | 1.00  | 1.00  | 0.90 |
| this repository (`examples/eval/self.jsonl`)                | BM25      | 18        | 0.33  | 0.72  | 0.89  | 0.55 |
| this repository                                             | hybrid    | 18        | 0.56  | 0.94  | 1.00  | 0.72 |

Embeddings help most where the wording of the question and the code differ (this
repository: every expected file is now in the top 5). On the small sample corpus they
cost a little at rank 1, mostly by pulling the PDF manual up. Hybrid queries take about
0.2 s on this repository, including the Ollama call that embeds the question.

A hit means the expected file (and line, or PDF page, when given) is in the
top k passages. The answer step sees the top 5, so hit@5 is what matters most for
answers. The second set is hard on purpose: this repo's README, prompts and tests
describe the code in the same words as the questions, so they often outrank the source
file (the right file is usually still in the top 5). Down-ranking tests and docs for
"where is X implemented?" questions is the first roadmap item. The numbers on this set
move whenever the docs change, so CI gates only the sample-corpus set. The chunk size and BM25 settings were picked with a
small sweep over both sets (see [ROADMAP.md](ROADMAP.md) for what could raise the scores).

## How it works

```
folder --walk--> loader --text--> chunker --chunks--> SQLite index (.lra/index.sqlite)
        .gitignore   pdftotext       ~40 lines,          files: size, mtime, sha1
        skip dirs    per page        cut at headings     chunks: path, lines, page, tokens
                                     and definitions     [embedding]
question --tokenize--> BM25 rank ----\
         --embed (opt)--> cosine rank --> reciprocal rank fusion --> top k passages
top k --> numbered sources prompt --> Ollama chat --> [n] citations checked --> path:line references
```

| module                                                                                   | job                                                                            |
| ---------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------ |
| [`loader.py`](src/local_repo_assistant/loader.py)                                        | walk the folder, apply ignore rules, read text, run `pdftotext` per page       |
| [`chunker.py`](src/local_repo_assistant/chunker.py)                                      | line-ranged chunks that prefer headings, `def`/`class`/`function`, blank lines |
| [`search.py`](src/local_repo_assistant/search.py)                                        | code-aware tokenizer (camelCase, snake_case), BM25, cosine, rank fusion        |
| [`index.py`](src/local_repo_assistant/index.py)                                          | SQLite store, incremental update, search                                       |
| [`answer.py`](src/local_repo_assistant/answer.py)                                        | prompt, citation checks, retry on citation-only replies, no-model fallback     |
| [`evaluate.py`](src/local_repo_assistant/evaluate.py)                                    | JSONL test sets, hit@k, MRR                                                    |
| [`ollama.py`](src/local_repo_assistant/ollama.py)                                        | tiny Ollama HTTP client (chat, embed, tags)                                    |
| [`cli.py`](src/local_repo_assistant/cli.py), [`web.py`](src/local_repo_assistant/web.py) | the `lra` command and the one-page web UI                                      |

Design choices worth knowing:

- **Lexical first.** BM25 over identifier-aware tokens is strong for code, where the
  question usually shares words with the answer ("retry", "port", "token"). It needs no
  model and no GPU, and it is instant.
- **Embeddings are opt-in.** `lra index PATH --embed-model nomic-embed-text` stores a
  vector per chunk and fuses both rankings. You need to `ollama pull nomic-embed-text`
  first (about 270 MB). On this repository it lifts hit@1 from 0.33 to 0.56 (see
  Retrieval quality). Chat models like `mistral` can't be used: Ollama refuses
  embeddings for them.
- **Whole-index rebuilds are automatic** when the chunker or the embedding model changes
  (a schema version is stored in the index).

## Embeddings (optional)

```bash
ollama pull nomic-embed-text
bin/lra index ~/code/my-project --embed-model nomic-embed-text
bin/lra ask -C ~/code/my-project "how do we authenticate webhook calls?"   # hybrid retrieval
bin/lra index ~/code/my-project --lexical-only                             # back to BM25 only
```

## Local CI

```bash
ci/run.sh --fast     # preflight, static (compileall, pyflakes, shellcheck), unit tests
ci/run.sh            # + e2e (real CLI on a copy of the corpus, incremental index, web page)
                     # + live (a real Ollama answer; prints SKIP: when Ollama is not running)
```

Reports land in `.data/ci/<run>/report.md`. There are no cloud runners.

## Limits

- Retrieval is lexical by default: a question that shares no words with the answer
  ("how long are readings kept?" vs "pruned after 90 days") can miss. Embeddings help.
- Scanned PDFs without a text layer give no text (there is no OCR yet). Without
  `pdftotext` installed, PDFs are skipped and listed in the index summary.
- Small models are uneven at citing. Qwen 1.5B is fast (about 1-4 s here) but sometimes
  cites the wrong source or answers with citations alone (we retry once). Mistral 7B is
  better but takes 2-19 s per answer on an M4.
- The whole index is loaded into memory per query. That is fine for tens of thousands of
  chunks; very large monorepos would want an on-disk inverted index (see the roadmap).
- The web page has no auth and binds to 127.0.0.1. Don't expose it to a network.

## Growing it

[ROADMAP.md](ROADMAP.md) lists now / next / later items, each small enough for one PR.
[`docs/prompts/`](docs/prompts/) holds ready-to-paste prompts for building the next items
with Claude, each with context, constraints and exact acceptance commands.

## Contributing

Issues and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) and the
[code of conduct](CODE_OF_CONDUCT.md). Please run `ci/run.sh --fast` before opening a PR.

## License

[MIT](LICENSE) © 2026 Noel Khan
