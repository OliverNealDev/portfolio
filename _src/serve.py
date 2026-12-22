"""Look at the site on this computer.

    python _src/serve.py [port] [open]

Python's own server can't send part of a file, which films need to loop, so this one can.
"""
import http.server, os, pathlib, re, sys, webbrowser

ROOT = pathlib.Path(__file__).resolve().parent.parent
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8347


class Handler(http.server.SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def __init__(self, *args, **kw):
        super().__init__(*args, directory=str(ROOT), **kw)

    def log_message(self, *args):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()

    def send_error(self, code, message=None, explain=None):
        if code == 404 and (ROOT / "404.html").exists():
            body = (ROOT / "404.html").read_bytes()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)
            return
        super().send_error(code, message, explain)

    def send_head(self):
        path = self.translate_path(self.path)
        part = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        self.left = None
        if not part or not os.path.isfile(path):
            return super().send_head()
        size = os.path.getsize(path)
        first = int(part[1]) if part[1] else max(0, size - int(part[2] or 0))
        last = min(int(part[2]), size - 1) if part[1] and part[2] else size - 1
        if first >= size:
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{size}")
            self.send_header("Content-Length", "0")
            self.end_headers()
            return None
        f = open(path, "rb")
        f.seek(first)
        self.left = last - first + 1
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Range", f"bytes {first}-{last}/{size}")
        self.send_header("Content-Length", str(self.left))
        self.end_headers()
        return f

    def copyfile(self, source, out):
        left = getattr(self, "left", None)
        try:
            if left is None:
                return super().copyfile(source, out)
            while left > 0 and (chunk := source.read(min(left, 1 << 16))):
                out.write(chunk)
                left -= len(chunk)
        except (ConnectionError, BrokenPipeError):
            self.close_connection = True


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 128  # a page asks for a dozen files at once, and the usual five would turn some away


if __name__ == "__main__":
    server = Server(("127.0.0.1", PORT), Handler)
    print(f"The site is at http://127.0.0.1:{PORT}  Close this window to stop it.", flush=True)
    if "open" in sys.argv:
        webbrowser.open(f"http://127.0.0.1:{PORT}")
    server.serve_forever()
