import time

import pytest
from conftest import FakeClient

from local_repo_assistant import loader
from local_repo_assistant.index import Index


def test_build_then_incremental_update(sample):
    idx = Index(sample)
    first = idx.update()
    assert first.added >= 12 and first.chunks > 0
    again = idx.update()
    assert (again.added, again.updated, again.removed) == (0, 0, 0)
    assert again.unchanged == first.added

    rules = sample / "src" / "greenhouse" / "rules.py"
    rules.write_text(rules.read_text().replace("VENT_OPEN_C = 29.0", "VENT_OPEN_C = 27.5"))
    (sample / "docs" / "decisions" / "0002-sqlite-over-postgres.md").unlink()
    (sample / "NOTES.md").write_text("# Notes\nThe greenhouse cat is called Basil.\n")
    third = idx.update()
    assert (third.added, third.updated, third.removed) == (1, 1, 1)
    top = idx.search("what is the cat called", 1)[0].chunk
    assert top.path == "NOTES.md"
    assert any("27.5" in h.chunk.text for h in idx.search("VENT_OPEN_C", 3))


def test_touch_without_content_change_is_unchanged(sample):
    idx = Index(sample)
    idx.update()
    readme = sample / "README.md"
    time.sleep(0.01)
    readme.write_text(readme.read_text())
    stats = idx.update()
    assert stats.updated == 0 and stats.added == 0


def test_index_dir_ignores_itself(sample):
    idx = Index(sample)
    idx.update()
    assert (sample / ".lra" / ".gitignore").read_text() == "*\n"
    assert not any(h.chunk.path.startswith(".lra") for h in idx.search("index", 20))


@pytest.mark.skipif(not loader.pdftotext_available(), reason="pdftotext not installed")
def test_reopen_reads_the_same_index(sample):
    Index(sample).update()
    idx = Index(sample)
    assert idx.count() > 0
    assert idx.search("which GPIO pin is the vent relay on", 1)[0].chunk.path == "manual/hardware-manual.pdf"


def test_embeddings_are_stored_and_fused(sample):
    client = FakeClient()
    idx = Index(sample)
    stats = idx.update("fake-embed", lambda texts: client.embed("fake-embed", texts))
    assert stats.embedded == stats.chunks
    assert idx.embed_model == "fake-embed"
    vec = client.embed("fake-embed", ["token"])[0]
    hits = idx.search("override token header", 3, vec)
    assert hits and all(h.score > 0 for h in hits)
    # Switching to lexical-only drops the embeddings and rebuilds.
    stats = idx.update("")
    assert stats.added > 0 and idx.embed_model == ""


def test_unreadable_pdf_is_skipped_not_fatal(sample, monkeypatch):
    def boom(path):
        raise RuntimeError("pdftotext not found")

    monkeypatch.setattr(loader, "read_pdf", boom)
    stats = Index(sample).update()
    assert any("hardware-manual.pdf" in s for s in stats.skipped)
    assert stats.chunks > 0
