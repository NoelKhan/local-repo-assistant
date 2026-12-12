import json

from conftest import ROOT

from local_repo_assistant import cli, loader


def test_index_then_ask_without_a_model(sample, capsys):
    assert cli.main(["index", str(sample)]) == 0
    assert "added" in capsys.readouterr().err
    assert cli.main(["ask", "-C", str(sample), "--no-llm", "how", "do", "I", "rotate", "the", "API", "token"]) == 0
    out = capsys.readouterr().out
    assert out.splitlines()[1].startswith("[1] docs/operations.md:")


def test_ask_json_falls_back_to_passages_when_ollama_is_down(sample, capsys, monkeypatch):
    monkeypatch.setenv("LRA_OLLAMA_URL", "http://127.0.0.1:9")  # nothing listens on the discard port
    assert cli.main(["ask", "-C", str(sample), "--json", "which header carries the override token"]) == 0
    captured = capsys.readouterr()
    data = json.loads(captured.out)
    assert data["model"] == "extractive" and data["sources"][0]["cite"].startswith("src/greenhouse/api.py")
    assert "showing passages instead" in captured.err


def test_search_prints_ranked_cites(sample, capsys):
    assert cli.main(["search", "-C", str(sample), "-k", "2", "nightly", "backup", "copies"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 2 and lines[0].startswith("1. docs/operations.md")


def test_eval_on_the_bundled_set_meets_the_floor(sample, tmp_path, capsys):
    cases = ROOT / "examples" / "eval" / "greenhouse.jsonl"
    lines = [line for line in cases.read_text().splitlines() if line.strip() and not line.startswith("//")]
    if not loader.pdftotext_available():
        # Without poppler the PDF is skipped at index time (see loader.read_pdf), so its
        # questions cannot be answered; score the rest against the same floor.
        lines = [line for line in lines if ".pdf" not in line]
        cases = tmp_path / "greenhouse-no-pdf.jsonl"
        cases.write_text("\n".join(lines) + "\n")
    assert cli.main(["eval", "-C", str(sample), str(cases), "--json", "--min-hit", "0.9"]) == 0
    m = json.loads(capsys.readouterr().out)
    assert m["questions"] == len(lines) >= 20 and m["hit@5"] >= 0.9


def test_custom_index_path(sample, tmp_path, capsys):
    db = tmp_path / "elsewhere" / "idx.sqlite"
    assert cli.main(["index", str(sample), "--index", str(db)]) == 0
    assert db.exists() and not (sample / ".lra").exists()


def test_ollama_errors_are_reported_not_raised(sample, capsys, monkeypatch):
    from local_repo_assistant.ollama import OllamaError

    def boom(self, *a, **kw):
        raise OllamaError("This server does not support embeddings")

    monkeypatch.setattr(cli.Session, "refresh", boom)
    assert cli.main(["index", str(sample)]) == 2
    assert "does not support embeddings" in capsys.readouterr().err
