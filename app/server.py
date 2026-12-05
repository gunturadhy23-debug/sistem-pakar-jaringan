"""Server web ringan (library standar Python) + API JSON untuk antarmuka browser."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from engine.inference_engine import InputError

ROOT = Path(__file__).resolve().parent.parent
STATIC_DIR = Path(__file__).parent / "static"
EXAMPLES_PATH = ROOT / "tests" / "test_cases.json"
MAX_BODY_BYTES = 64 * 1024

# Daftar putih file statis: mencegah path traversal.
STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
}


def _load_examples():
    try:
        cases = json.loads(EXAMPLES_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    return [{"id": c["id"], "name": c["name"], "facts": c["facts"]} for c in cases if c["facts"]]


def make_server(engine, host, port):
    kb = engine.kb
    knowledge_payload = {
        "meta": kb.meta,
        "categories": kb.categories,
        "cf_levels": kb.cf_levels,
        "symptoms": list(kb.symptoms.values()),
        "examples": _load_examples(),
        "rule_count": len(kb.rules),
    }

    class Handler(BaseHTTPRequestHandler):
        def _send(self, status, body, content_type):
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status, payload):
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self._send(status, body, "application/json; charset=utf-8")

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path == "/api/knowledge":
                return self._json(200, knowledge_payload)
            if path in STATIC_FILES:
                filename, content_type = STATIC_FILES[path]
                return self._send(200, (STATIC_DIR / filename).read_bytes(), content_type)
            self._json(404, {"error": "Halaman tidak ditemukan."})

        def do_POST(self):
            if self.path != "/api/diagnose":
                return self._json(404, {"error": "Endpoint tidak ditemukan."})
            try:
                length = int(self.headers.get("Content-Length", 0))
                if not 0 < length <= MAX_BODY_BYTES:
                    raise InputError("Ukuran permintaan tidak valid.")
                payload = json.loads(self.rfile.read(length))
                result = engine.diagnose(payload.get("facts", {}))
            except json.JSONDecodeError:
                return self._json(400, {"error": "Isi permintaan bukan JSON yang valid."})
            except (InputError, ValueError, AttributeError) as exc:
                return self._json(400, {"error": str(exc)})
            self._json(200, result)

        def log_message(self, fmt, *args):  # log ringkas
            print(f"  {self.command} {self.path} -> {args[1] if len(args) > 1 else ''}")

    return ThreadingHTTPServer((host, port), Handler)
