import json

import pytest

from local_repo_assistant.chunker import Chunk
from local_repo_assistant.evaluate import Case, load_cases, matches, metrics, report, run


def test_matches_path_line_and_page():
    c = Chunk("a.py", 10, 20, "x")
    assert matches(c, "a.py") and matches(c, "a.py:15") and not matches(c, "a.py:21")
    assert not matches(c, "b.py")
    assert matches(Chunk("m.pdf", 5, 9, "x", page=2), "m.pdf:p2")


def test_run_and_metrics():
    corpus = {
        "q1": [Chunk("a.py", 1, 5, "")],
        "q2": [Chunk("x.py", 1, 5, ""), Chunk("b.md", 1, 9, "")],
        "q3": [Chunk("x.py", 1, 5, "")],
    }
    cases = [Case("q1", ["a.py:3"]), Case("q2", ["b.md"]), Case("q3", ["c.md"])]
    results = run(cases, lambda q, k: corpus[q][:k], 5)
    assert [r.rank for r in results] == [1, 2, None]
    m = metrics(results)
    assert m["hit@1"] == pytest.approx(1 / 3) and m["hit@3"] == pytest.approx(2 / 3)
    assert m["mrr"] == pytest.approx((1 + 0.5) / 3)
    assert "q3 -> rank miss" in report(results, m)


def test_load_cases_skips_comments_and_validates(tmp_path):
    f = tmp_path / "c.jsonl"
    f.write_text("// comment\n" + json.dumps({"q": "a", "expect": ["x"]}) + "\n\n")
    assert load_cases(f) == [Case("a", ["x"])]
    f.write_text(json.dumps({"q": "a"}) + "\n")
    with pytest.raises(ValueError):
        load_cases(f)
