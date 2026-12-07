"""Local server for the upload helper: serves upload-helper/ and can reveal upload files in Finder.

Usage: python helper_server.py [port]      (binds to 127.0.0.1 only)
POST /api/reveal {"path": "/abs/path"}  -> `open -R` (file) or `open` (folder), ONLY for paths inside upload-helper/files.
Guards: localhost Host/Origin only and a custom header, so other websites cannot trigger it.
"""
import json, os, subprocess, sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.environ.get("MAKERWORLD_HELPER_DIR") or os.path.join(os.getcwd(), "upload-helper")   # run from the project root
FILES = os.path.realpath(os.path.join(ROOT, "files"))
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
OK_HOSTS = {f"localhost:{PORT}", f"127.0.0.1:{PORT}"}


class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def log_message(self, *a): pass

    def _json(self, code, obj):
        b = json.dumps(obj).encode(); self.send_response(code)
        self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)

    def do_POST(self):
        origin = self.headers.get("Origin")
        if self.path != "/api/reveal" or self.headers.get("Host") not in OK_HOSTS or self.headers.get("X-Helper") != "1" \
           or (origin and origin.replace("http://", "") not in OK_HOSTS):
            return self._json(403, {"error": "forbidden"})
        try: p = os.path.realpath(json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))["path"])
        except Exception: return self._json(400, {"error": "bad request"})
        if not (p == FILES or p.startswith(FILES + os.sep)) or not os.path.exists(p):
            return self._json(404, {"error": "not an upload file"})
        subprocess.run(["open", "-R", p] if os.path.isfile(p) else ["open", p], check=False)
        self._json(200, {"ok": True})


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
