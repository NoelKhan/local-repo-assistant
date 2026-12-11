import json
import threading
import urllib.request
from http.server import HTTPServer
from types import SimpleNamespace

import pytest

from local_repo_assistant.index import Index
from local_repo_assistant.web import make_handler


class StubSession:
    def __init__(self, root):
        self.root = root
        self.args = SimpleNamespace(no_llm=True)
        self.index = Index(root)
        self.index.update()

    def answer(self, q):
        from local_repo_assistant.answer import extractive_answer

        return extractive_answer(q, self.index.search(q, 3))


def test_page_and_api(sample):
    try:
        server = HTTPServer(("127.0.0.1", 0), make_handler(StubSession(sample)))
    except PermissionError:
        pytest.skip("local port binding is not allowed here")
    thread = threading.Thread(target=server.handle_request)
    thread.start()
    base = "http://127.0.0.1:%d" % server.server_port
    page = urllib.request.urlopen(base + "/").read().decode()
    assert "local-repo-assistant" in page and str(sample) in page
    thread.join()
    thread = threading.Thread(target=server.handle_request)
    thread.start()
    req = urllib.request.Request(
        base + "/api/ask",
        data=json.dumps({"q": "rotate the API token"}).encode(),
        headers={"Content-Type": "application/json"},
    )
    data = json.loads(urllib.request.urlopen(req).read())
    thread.join()
    server.server_close()
    assert data["model"] == "extractive" and data["sources"][0]["cite"].startswith("docs/operations.md")
