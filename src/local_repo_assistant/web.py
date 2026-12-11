"""A tiny local web page: one text box, answers with clickable-looking citations.

Standard library only (http.server, one request at a time, since the index
is one SQLite connection). It binds to 127.0.0.1 by default and has
no auth, so it is for your own machine, not a network.
"""

from __future__ import annotations

import html
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>local-repo-assistant</title>
<style>
 :root { color-scheme: light dark; --fg:#1d1d1f; --bg:#fbfbfd; --muted:#6e6e73; --line:#d2d2d7; --accent:#0a66c2; }
 @media (prefers-color-scheme: dark) { :root { --fg:#f5f5f7; --bg:#161617; --muted:#a1a1a6; --line:#3a3a3c; --accent:#5aa9ff; } }
 body { font: 16px/1.5 -apple-system, system-ui, sans-serif; color: var(--fg); background: var(--bg);
        max-width: 760px; margin: 0 auto; padding: 24px 16px; }
 h1 { font-size: 20px; margin: 0 0 4px; } .root { color: var(--muted); font-size: 13px; margin-bottom: 16px; }
 form { display: flex; gap: 8px; } input[type=text] { flex: 1; padding: 10px; font: inherit;
        border: 1px solid var(--line); border-radius: 8px; background: transparent; color: inherit; }
 button { padding: 10px 16px; font: inherit; border: 0; border-radius: 8px; background: var(--accent); color: #fff; }
 label { font-size: 13px; color: var(--muted); display: block; margin: 8px 0 16px; }
 #answer { white-space: pre-wrap; } ol { padding-left: 20px; } code { font-size: 13px; }
 .muted { color: var(--muted); }
</style></head><body>
<h1>local-repo-assistant</h1><div class="root">__ROOT__</div>
<form id="f"><input type="text" id="q" placeholder="Ask about these files" autofocus><button>Ask</button></form>
<label><input type="checkbox" id="nollm"> passages only (no model)</label>
<div id="answer" class="muted"></div><ol id="sources"></ol>
<script>
const f = document.getElementById('f'), a = document.getElementById('answer'), s = document.getElementById('sources');
f.addEventListener('submit', async (e) => {
  e.preventDefault();
  a.textContent = 'Thinking...'; a.className = 'muted'; s.innerHTML = '';
  const r = await fetch('/api/ask', { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ q: document.getElementById('q').value, no_llm: document.getElementById('nollm').checked }) });
  const j = await r.json();
  a.className = ''; a.textContent = j.error || j.answer;
  for (const src of j.sources || []) { const li = document.createElement('li'); const c = document.createElement('code');
    c.textContent = src.cite; li.appendChild(c); s.appendChild(li); }
});
</script></body></html>"""


def make_handler(session):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):  # keep the terminal quiet
            pass

        def _send(self, code, body, ctype):
            data = body.encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path != "/":
                return self._send(404, "not found", "text/plain")
            self._send(200, PAGE.replace("__ROOT__", html.escape(str(session.root))), "text/html; charset=utf-8")

        def do_POST(self):
            if self.path != "/api/ask":
                return self._send(404, "not found", "text/plain")
            try:
                length = min(int(self.headers.get("Content-Length", 0)), 20000)
                body = json.loads(self.rfile.read(length) or b"{}")
                q = str(body.get("q", "")).strip()
                if not q:
                    return self._send(400, json.dumps({"error": "empty question"}), "application/json")
                session.args.no_llm = bool(body.get("no_llm"))
                ans = session.answer(q)
                out = {"answer": ans.text, "model": ans.model, "sources": [{"cite": h.chunk.cite} for h in ans.sources]}
                self._send(200, json.dumps(out), "application/json")
            except Exception as e:  # report, don't crash the server
                self._send(500, json.dumps({"error": str(e)[:300]}), "application/json")

    return Handler


def serve(session, host: str = "127.0.0.1", port: int = 8765) -> None:
    server = HTTPServer((host, port), make_handler(session))
    print("serving %s on http://%s:%d (Ctrl-C to stop)" % (session.root, host, port))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
