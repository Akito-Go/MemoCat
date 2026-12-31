# -*- coding: utf-8 -*-
"""本地 HTTP：网页编辑器读写 memos.json。"""
import hashlib
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

from .config import INDEX_HTML
from .store import Conflict, DataError, lock, log, read_doc, write_doc


def revision(doc):
    data = json.dumps(doc, sort_keys=True).encode()
    return '"' + hashlib.sha256(data).hexdigest() + '"'



class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body=b"", ctype="text/html; charset=utf-8", etag=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        if etag:
            self.send_header("ETag", etag)
        self.end_headers()
        try:
            self.wfile.write(body)
        except Exception:
            pass

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            try:
                with open(INDEX_HTML, "rb") as f:
                    return self._send(200, f.read())
            except Exception:
                return self._send(404, "index.html missing".encode())
        if path == "/api/log":
            q = parse_qs(urlparse(self.path).query)
            log("JS: %s" % q.get("m", [""])[0][:200])
            return self._send(200, b'{"ok":true}', "application/json")
        if path == "/api/memos":
            try:
                doc = read_doc()
            except DataError:
                return self._send(503, b'{"ok":false}', "application/json")
            body = json.dumps(doc, ensure_ascii=False).encode("utf-8")
            return self._send(200, body, "application/json; charset=utf-8", revision(doc))
        self._send(404, b"not found")

    def do_POST(self):
        if self.path.split("?")[0] == "/api/memos":
            try:
                n = int(self.headers.get("Content-Length", 0))
                d = json.loads(self.rfile.read(n).decode("utf-8"))
                expected = self.headers.get("If-Match")
                with lock:
                    if not expected:
                        return self._send(428, b'{"ok":false}', "application/json")
                    base = read_doc()
                    if expected != revision(base):
                        return self._send(412, b'{"ok":false}', "application/json")
                    write_doc(d, expected=base)
                return self._send(200, b'{"ok":true}', "application/json", revision(d))
            except Conflict:
                return self._send(409, b'{"ok":false}', "application/json")
            except DataError:
                return self._send(503, b'{"ok":false}', "application/json")
            except (ValueError, TypeError, OverflowError, RecursionError):
                return self._send(400, b'{"ok":false}', "application/json")
        self._send(404, b"not found")


class _Server(ThreadingHTTPServer):
    """关掉 allow_reuse_address：Windows 上 SO_REUSEADDR 会让两个程序同时绑定
    同一端口且连接归属不确定（本机就撞过一次），必须关掉才能检测到端口被占。"""
    allow_reuse_address = False
    daemon_threads = True
