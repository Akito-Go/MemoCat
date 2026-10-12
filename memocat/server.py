# -*- coding: utf-8 -*-
"""本地 HTTP：网页编辑器读写 memos.json。"""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

from .config import BASE
from .store import log, read_doc, write_doc


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body=b"", ctype="text/html; charset=utf-8"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        try:
            self.wfile.write(body)
        except Exception:
            pass

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            try:
                with open(os.path.join(BASE, "index.html"), "rb") as f:
                    return self._send(200, f.read())
            except Exception:
                return self._send(404, "index.html missing".encode())
        if path == "/api/log":
            q = parse_qs(urlparse(self.path).query)
            log("JS: %s" % q.get("m", [""])[0][:200])
            return self._send(200, b'{"ok":true}', "application/json")
        if path == "/api/memos":
            body = json.dumps(read_doc(), ensure_ascii=False).encode("utf-8")
            return self._send(200, body, "application/json; charset=utf-8")
        self._send(404, b"not found")

    def do_POST(self):
        if self.path.split("?")[0] == "/api/memos":
            try:
                n = int(self.headers.get("Content-Length", 0))
                d = json.loads(self.rfile.read(n).decode("utf-8"))
                if not isinstance(d, dict):
                    raise ValueError("bad doc")
                write_doc(d)
                return self._send(200, b'{"ok":true}', "application/json")
            except Exception:
                return self._send(400, b'{"ok":false}', "application/json")
        self._send(404, b"not found")


class _Server(ThreadingHTTPServer):
    """关掉 allow_reuse_address：Windows 上 SO_REUSEADDR 会让两个程序同时绑定
    同一端口且连接归属不确定（本机就撞过一次），必须关掉才能检测到端口被占。"""
    allow_reuse_address = False
    daemon_threads = True
