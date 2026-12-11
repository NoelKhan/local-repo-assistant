import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "examples" / "corpus" / "greenhouse"


@pytest.fixture
def sample(tmp_path):
    """A private copy of the sample corpus, so tests can edit files and keep their own index."""
    dest = tmp_path / "greenhouse"
    shutil.copytree(SAMPLE, dest, ignore=shutil.ignore_patterns(".lra"))
    return dest


class FakeClient:
    """Stands in for ollama.Client: records calls and returns canned text."""

    def __init__(self, reply="The vent opens at 29 C [1].", up=True):
        self.reply = reply
        self.up = up
        self.calls = []

    def available(self):
        return self.up

    def chat(self, model, messages, options=None, timeout=300):
        self.calls.append((model, messages))
        return self.reply

    def embed(self, model, texts, timeout=300):
        # A toy embedding: counts of a few words. Good enough to test the plumbing.
        words = ["vent", "gpio", "token", "backup", "humidity"]
        return [[float(t.lower().count(w)) + 0.01 for w in words] for t in texts]
