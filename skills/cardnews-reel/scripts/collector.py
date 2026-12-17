"""One job, one Chrome extension, loopback only."""
import base64
import io
import secrets
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

from PIL import Image


def receive(home, folder, missing):
    key = (home / "extension.key").read_text().strip()
    job = secrets.token_hex(16)
    pending = folder / "pending.txt"
    queue = list(missing)
    started = False
    error = None
    deadline = time.monotonic() + 1800

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def setup(self):
            super().setup()
            self.connection.settimeout(15)

        def do_POST(self):
            nonlocal started, error, deadline
            if (self.headers.get("Host") != "127.0.0.1:18768" or not key or
                    not secrets.compare_digest(self.headers.get("X-Reel-Key", ""), key)):
                self.send_error(403)
                return
            import json
            result = {}
            if self.path == "/start":
                if not started:
                    started = True
                    result = {"id": job}
                    print("Chrome extension connected", flush=True)
            elif not started or not self.path.endswith("/" + job):
                self.send_error(404)
                return
            elif queue:
                index, path = queue[0]
                op = self.path.split("/")[1]
                try:
                    if op == "next" and not pending.exists():
                        result = {"prompt": (folder / "prompts" / f"{index:02}.txt").read_text(encoding="utf-8")}
                    elif op == "sent" and not pending.exists():
                        pending.write_text(path.name)
                        print("Sending", path.name, flush=True)
                    elif op == "image" and pending.read_text() == path.name:
                        size = int(self.headers["Content-Length"])
                        if not 0 < size <= 28_000_000:
                            raise ValueError("Invalid image size")
                        raw = base64.b64decode(self.rfile.read(size), validate=True)
                        with Image.open(io.BytesIO(raw)) as im:
                            if im.format != "PNG" or not (512 <= im.width < im.height <= 8192 and im.height >= 768):
                                raise ValueError("Unexpected image dimensions")
                            tmp = path.with_suffix(".tmp")
                            im.convert("RGB").save(tmp, format="PNG")
                            tmp.replace(path)
                        queue.pop(0)
                        pending.unlink()
                        deadline = time.monotonic() + 1800
                        print("Saved", path.name, flush=True)
                        result = {"done": not queue}
                    else:
                        raise ValueError("Inspect the dedicated ChatGPT tab before continuing")
                except Exception as exc:
                    error = exc
                    self.send_error(409)
                    return
            payload = json.dumps(result).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    with HTTPServer(("127.0.0.1", 18768), Handler) as server:
        server.timeout = 1
        print("Waiting for Cardnews Reel in Chrome. Click its icon to start now.", flush=True)
        while queue and not error:
            if time.monotonic() > deadline:
                raise TimeoutError("Collection timed out. Inspect Chrome before resuming.")
            server.handle_request()
        if error:
            raise error
