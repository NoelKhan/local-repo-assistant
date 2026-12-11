from conftest import FakeClient

from local_repo_assistant.answer import (
    DEFAULT_MODEL,
    NOT_FOUND,
    SMALL_MODEL,
    build_prompt,
    check_citations,
    extractive_answer,
    llm_answer,
    resolve_model,
)
from local_repo_assistant.chunker import Chunk
from local_repo_assistant.index import Hit


def hits():
    return [
        Hit(Chunk("src/rules.py", 7, 9, "VENT_OPEN_C = 29.0"), 3.0),
        Hit(Chunk("docs/ops.md", 1, 4, "# Ops\nrestart with systemctl"), 1.0),
    ]


def test_resolve_model_aliases():
    assert resolve_model(None) == DEFAULT_MODEL == "mistral:7b-instruct"
    assert resolve_model("qwen") == SMALL_MODEL
    assert resolve_model("llama3:8b") == "llama3:8b"


def test_prompt_numbers_sources_with_citations():
    prompt = build_prompt("When does the vent open?", hits())
    assert "[1] src/rules.py:7-9" in prompt and "[2] docs/ops.md:1-4" in prompt
    assert prompt.rstrip().endswith("Answer (with [n] citations):")


def test_check_citations_drops_out_of_range():
    text, valid, invalid = check_citations("Opens at 29 C [1][7]. Restart [2].", 2)
    assert valid == [1, 2] and invalid == [7]
    assert "[7]" not in text and "[1]" in text


def test_llm_answer_maps_citations_back_to_files():
    client = FakeClient("The vent opens at 29.0 C [1].")
    ans = llm_answer(client, "m", "When does the vent open?", hits())
    assert ans.cited == [1] and ans.references() == ["[1] src/rules.py:7-9"]
    model, messages = client.calls[0]
    assert model == "m" and messages[0]["role"] == "system" and "[1] src/rules.py:7-9" in messages[-1]["content"]


def test_llm_answer_passes_history_before_the_question():
    client = FakeClient()
    history = [{"role": "user", "content": "earlier"}, {"role": "assistant", "content": "reply"}]
    llm_answer(client, "m", "follow-up", hits(), history)
    roles = [m["role"] for m in client.calls[0][1]]
    assert roles == ["system", "user", "assistant", "user"]


def test_no_hits_means_not_found_without_calling_the_model():
    client = FakeClient()
    assert llm_answer(client, "m", "q", []).text == NOT_FOUND
    assert not client.calls
    assert extractive_answer("q", []).text == NOT_FOUND


def test_extractive_answer_lists_passages():
    ans = extractive_answer("q", hits())
    assert "[1] src/rules.py:7-9" in ans.text and "VENT_OPEN_C" in ans.text
    assert ans.model == "extractive"


class Scripted(FakeClient):
    def __init__(self, replies):
        super().__init__()
        self.replies = list(replies)

    def chat(self, model, messages, options=None, timeout=300):
        self.calls.append((model, list(messages)))
        return self.replies.pop(0)


def test_citation_only_reply_is_retried_once():
    client = Scripted(["[1] [2]", "It opens at 29 C [1]."])
    ans = llm_answer(client, "m", "q", hits())
    assert ans.text == "It opens at 29 C [1]." and len(client.calls) == 2
    assert "citations alone" in client.calls[1][1][-1]["content"]


def test_model_written_reference_list_is_removed():
    client = FakeClient("Opens at 29 C [1].\n\n[References]\n[1] src/rules.py:7-9\n[9] made/up.py")
    ans = llm_answer(client, "m", "q", hits())
    assert ans.text == "Opens at 29 C [1]." and ans.invalid == []
