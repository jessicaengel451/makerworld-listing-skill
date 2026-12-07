"""Local server for the upload helper: serves upload-helper/ and can reveal upload files in Finder.

Usage: python helper_server.py [port]      (binds to 127.0.0.1 only)
POST /api/reveal {"path": "/abs/path"} or {"paths": [...]}  -> `open -R` (files, all selected in one Finder window) or `open` (folder), ONLY for paths inside upload-helper/files.
Guards: localhost Host/Origin only and a custom header, so other websites cannot trigger it.
"""
import json, os, subprocess, sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "upload-helper")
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
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            raw = body["paths"] if "paths" in body else [body["path"]]
            ps = [os.path.realpath(x) for x in raw]
            assert isinstance(raw, list) and 0 < len(ps) <= 64
        except Exception: return self._json(400, {"error": "bad request"})
        if not all((p == FILES or p.startswith(FILES + os.sep)) and os.path.exists(p) for p in ps):
            return self._json(404, {"error": "not an upload file"})
        if len(ps) == 1 and os.path.isdir(ps[0]): subprocess.run(["open", ps[0]], check=False)
        else: subprocess.run(["open", "-R"] + ps, check=False)   # several paths -> one Finder window with all selected
        self._json(200, {"ok": True})


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
