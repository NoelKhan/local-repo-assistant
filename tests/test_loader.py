from pathlib import Path

import pytest

from local_repo_assistant import loader


def write(p: Path, text: str):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return p


def test_iter_files_skips_vendored_dirs_and_ignored_patterns(tmp_path):
    write(tmp_path / "a.py", "x = 1\n")
    write(tmp_path / "node_modules" / "lib.js", "x\n")
    write(tmp_path / ".git" / "config", "x\n")
    write(tmp_path / "secret.log", "x\n")
    write(tmp_path / "build.md", "x\n")
    write(tmp_path / "gen" / "out.py", "x\n")
    write(tmp_path / ".gitignore", "*.log\ngen/\n")
    write(tmp_path / "package-lock.json", "{}")
    write(tmp_path / "pic.png", "x")
    names = [p.relative_to(tmp_path).as_posix() for p in loader.iter_files(tmp_path)]
    assert names == ["a.py", "build.md"]


def test_lraignore_and_anchored_patterns(tmp_path):
    write(tmp_path / "docs" / "keep.md", "x\n")
    write(tmp_path / "docs" / "drafts" / "skip.md", "x\n")
    write(tmp_path / ".lraignore", "/docs/drafts/*\n")
    names = [p.relative_to(tmp_path).as_posix() for p in loader.iter_files(tmp_path)]
    assert names == ["docs/keep.md"]


def test_read_document_skips_binary_and_empty(tmp_path):
    (tmp_path / "bin.py").write_bytes(b"\x00\x01abc")
    (tmp_path / "empty.md").write_text("  \n")
    assert loader.read_document(tmp_path / "bin.py", tmp_path) is None
    assert loader.read_document(tmp_path / "empty.md", tmp_path) is None


def test_read_document_keeps_lines(tmp_path):
    p = write(tmp_path / "src" / "m.py", "a\nb\n")
    doc = loader.read_document(p, tmp_path)
    assert doc.path == "src/m.py" and doc.lines == ["a", "b"] and doc.pages is None


@pytest.mark.skipif(not loader.pdftotext_available(), reason="pdftotext not installed")
def test_read_pdf_tracks_pages(tmp_path):
    import subprocess
    import sys

    root = Path(__file__).resolve().parents[1]
    pages = tmp_path / "pages.txt"
    pages.write_text("first page text\n---\nsecond page about pumps\n")
    pdf = tmp_path / "m.pdf"
    subprocess.run([sys.executable, str(root / "scripts" / "make_sample_pdf.py"), str(pdf), str(pages)], check=True)
    doc = loader.read_document(pdf, tmp_path)
    pumps = [i for i, line in enumerate(doc.lines) if "pumps" in line]
    assert doc.pages[pumps[0]] == 2
    assert doc.pages[0] == 1
