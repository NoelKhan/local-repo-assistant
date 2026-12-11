"""Command line: lra index | ask | chat | search | eval | serve."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import List, Optional

from . import __version__
from .answer import Answer, extractive_answer, llm_answer, resolve_model
from .evaluate import load_cases, metrics, report, run
from .index import Index, embed_text
from .ollama import Client, OllamaError


def make_client() -> Client:
    return Client(os.environ.get("LRA_OLLAMA_URL", "http://127.0.0.1:11434"))


class Session:
    """An opened index plus the model settings for one command."""

    def __init__(self, args: argparse.Namespace):
        self.args = args
        self.root = Path(args.root).resolve()
        if not self.root.is_dir():
            raise SystemExit("not a folder: %s" % self.root)
        self.index = Index(self.root, Path(args.index) if args.index else None)
        self.client = make_client()

    def embedder(self, model: str):
        return lambda texts: self.client.embed(model, texts)

    def refresh(self, embed_model: Optional[str] = None, quiet: bool = False) -> None:
        model = self.index.embed_model if embed_model is None else embed_model
        if model and not self.client.available():
            raise SystemExit("the index uses embeddings from %s but Ollama is not running" % model)
        stats = self.index.update(model, self.embedder(model) if model else None)
        if not quiet:
            print("index: %s" % stats.summary(), file=sys.stderr)

    def search(self, question: str, k: int):
        vector = None
        model = self.index.embed_model
        if model:
            try:
                vector = self.client.embed(model, [embed_text(model, question, True)])[0]
            except OllamaError as e:
                print("warning: %s; using BM25 only" % e, file=sys.stderr)
        return self.index.search(question, k, vector)

    def answer(self, question: str, history=()) -> Answer:
        hits = self.search(question, self.args.k)
        if self.args.no_llm:
            return extractive_answer(question, hits)
        model = resolve_model(self.args.model)
        try:
            return llm_answer(self.client, model, question, hits, history)
        except OllamaError as e:
            print("warning: %s; showing passages instead" % e, file=sys.stderr)
            return extractive_answer(question, hits)


def print_answer(ans: Answer, as_json: bool) -> None:
    if as_json:
        print(
            json.dumps(
                {
                    "answer": ans.text,
                    "model": ans.model,
                    "sources": [
                        {"n": n, "cite": h.chunk.cite, "score": round(h.score, 4)} for n, h in enumerate(ans.sources, 1)
                    ],
                    "cited": ans.cited,
                    "invalid_citations": ans.invalid,
                },
                indent=2,
            )
        )
        return
    print(ans.text)
    if ans.model != "extractive" and ans.sources:
        print("\nSources:")
        for ref in ans.references():
            print("  " + ref)
    if ans.invalid:
        print("(dropped citations to missing sources: %s)" % ", ".join(map(str, ans.invalid)))


def cmd_index(args) -> int:
    s = Session(args)
    if args.reset and s.index.db_path.exists():
        s.index.close()
        s.index.db_path.unlink()
        s.index = Index(s.root, s.index.db_path)
    if args.embed_model:
        if not s.client.available():
            raise SystemExit("--embed-model needs Ollama running at %s" % s.client.base_url)
        if not s.client.has_model(args.embed_model):
            raise SystemExit("%s is not installed; run: ollama pull %s" % (args.embed_model, args.embed_model))
    embed = args.embed_model if args.embed_model is not None else ("" if args.lexical_only else None)
    s.refresh(embed)
    print("index file: %s" % s.index.db_path)
    return 0


def cmd_ask(args) -> int:
    s = Session(args)
    if not args.no_update:
        s.refresh(quiet=args.json)
    print_answer(s.answer(" ".join(args.question)), args.json)
    return 0


def cmd_search(args) -> int:
    s = Session(args)
    if not args.no_update:
        s.refresh(quiet=True)
    for n, hit in enumerate(s.search(" ".join(args.query), args.k), 1):
        first = hit.chunk.text.splitlines()[0][:100]
        print("%d. %-40s %.3f  %s" % (n, hit.chunk.cite, hit.score, first))
    return 0


def cmd_chat(args) -> int:
    s = Session(args)
    s.refresh()
    history: List[dict] = []
    print("Asking about %s. Empty line or Ctrl-D to quit." % s.root)
    while True:
        try:
            q = input("\n? ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if not q or q in {"exit", "quit"}:
            return 0
        ans = s.answer(q, history[-4:])
        print()
        print_answer(ans, False)
        # Keep the questions and answers, not the sources, so follow-ups stay cheap.
        history += [{"role": "user", "content": q}, {"role": "assistant", "content": ans.text}]


def cmd_eval(args) -> int:
    s = Session(args)
    if not args.no_update:
        s.refresh(quiet=True)
    results = run(load_cases(Path(args.cases)), lambda q, k: [h.chunk for h in s.search(q, k)], args.k)
    key = "hit@%d" % args.k
    m = metrics(results, sorted({1, 3, args.k}))
    if args.json:
        print(json.dumps(m, indent=2))
    else:
        print(report(results, m))
    if args.min_hit is not None and m[key] < args.min_hit:
        print("hit rate below %.2f" % args.min_hit, file=sys.stderr)
        return 1
    return 0


def cmd_serve(args) -> int:
    from .web import serve

    s = Session(args)
    s.refresh()
    serve(s, args.host, args.port)
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="lra", description="Offline answers about any local folder, with file:line citations."
    )
    p.add_argument("--version", action="version", version="lra " + __version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp, root_positional=False):
        if root_positional:
            sp.add_argument("root", nargs="?", default=".", help="folder to index (default: current)")
        else:
            sp.add_argument("-C", "--root", default=".", help="folder to ask about (default: current)")
        sp.add_argument("--index", help="index file (default: <root>/.lra/index.sqlite)")

    def answering(sp):
        sp.add_argument(
            "-m", "--model", default=os.environ.get("LRA_MODEL"), help="Ollama model or alias: mistral (default), qwen"
        )
        sp.add_argument("-k", type=int, default=5, help="passages to retrieve (default 5)")
        sp.add_argument("--no-llm", action="store_true", help="show the best passages, no model")

    sp = sub.add_parser("index", help="build or update the index")
    common(sp, True)
    sp.add_argument("--embed-model", help="also store Ollama embeddings, e.g. nomic-embed-text")
    sp.add_argument("--lexical-only", action="store_true", help="drop stored embeddings and use BM25 only")
    sp.add_argument("--reset", action="store_true", help="rebuild from scratch")
    sp.set_defaults(func=cmd_index)

    sp = sub.add_parser("ask", help="answer one question")
    common(sp)
    answering(sp)
    sp.add_argument("question", nargs="+")
    sp.add_argument("--json", action="store_true")
    sp.add_argument("--no-update", action="store_true", help="skip the incremental re-index")
    sp.set_defaults(func=cmd_ask)

    sp = sub.add_parser("search", help="show ranked passages only")
    common(sp)
    sp.add_argument("query", nargs="+")
    sp.add_argument("-k", type=int, default=5)
    sp.add_argument("--no-update", action="store_true")
    sp.set_defaults(func=cmd_search)

    sp = sub.add_parser("chat", help="interactive questions with short memory")
    common(sp)
    answering(sp)
    sp.set_defaults(func=cmd_chat)

    sp = sub.add_parser("eval", help="measure retrieval hit rate on a JSONL test set")
    common(sp)
    sp.add_argument("cases")
    sp.add_argument("-k", type=int, default=5)
    sp.add_argument("--json", action="store_true")
    sp.add_argument("--min-hit", type=float, help="exit 1 when hit@k is below this")
    sp.add_argument("--no-update", action="store_true")
    sp.set_defaults(func=cmd_eval)

    sp = sub.add_parser("serve", help="tiny local web page on 127.0.0.1")
    common(sp)
    answering(sp)
    sp.add_argument("--host", default="127.0.0.1")
    sp.add_argument("--port", type=int, default=8765)
    sp.set_defaults(func=cmd_serve)
    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = parser().parse_args(argv)
    try:
        return args.func(args)
    except OllamaError as e:
        print("error: %s" % e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
