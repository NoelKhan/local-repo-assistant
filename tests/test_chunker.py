from local_repo_assistant.chunker import Chunk, chunk_document
from local_repo_assistant.loader import Document


def test_small_file_is_one_chunk_with_line_range():
    doc = Document("a.py", ["x = 1", "", "y = 2"])
    [c] = chunk_document(doc)
    assert (c.start, c.end, c.cite) == (1, 3, "a.py:1-3")


def test_long_file_prefers_definition_boundaries():
    lines = []
    for n in range(6):
        lines += ["def f%d():" % n] + ["    x = %d" % i for i in range(9)] + [""]
    chunks = chunk_document(Document("m.py", lines), max_lines=24, min_lines=6)
    assert len(chunks) > 1
    for c in chunks[1:]:
        assert c.text.startswith("def "), c.text[:20]
    covered = set()
    for c in chunks:
        covered.update(range(c.start, c.end + 1))
    assert covered >= set(range(1, len(lines)))


def test_plain_text_windows_overlap_and_cover_everything():
    lines = ["word %d" % i for i in range(100)]
    chunks = chunk_document(Document("t.txt", lines), max_lines=20, min_lines=5, overlap=4)
    assert chunks[0].start == 1 and chunks[-1].end == 100
    assert chunks[1].start <= chunks[0].end  # overlap


def test_markdown_heading_is_recorded():
    lines = ["# Title", "intro"] + ["text"] * 30 + ["## Setup", "run make"] + ["more"] * 10
    chunks = chunk_document(Document("README.md", lines), max_lines=24, min_lines=6)
    setup = [c for c in chunks if "run make" in c.text][0]
    assert setup.heading == "Setup"


def test_pdf_chunks_never_span_pages():
    doc = Document("m.pdf", ["p1 a", "p1 b", "p2 a", "p2 b"], pages=[1, 1, 2, 2])
    chunks = chunk_document(doc)
    assert [(c.page, c.start, c.end) for c in chunks] == [(1, 1, 2), (2, 3, 4)]
    assert chunks[1].cite == "m.pdf:p2"


def test_single_line_cite():
    assert Chunk("a.py", 7, 7, "x").cite == "a.py:7"
