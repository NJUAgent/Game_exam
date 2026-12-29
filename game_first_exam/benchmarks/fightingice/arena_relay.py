"""One trial-local request stream; only the host can open the Docker exec pipe."""
from http.server import BaseHTTPRequestHandler, HTTPServer
from concurrent.futures import ThreadPoolExecutor
import json
import sys
import uuid

from arena_client import REQUEST_LIMIT


class Handler(BaseHTTPRequestHandler):
    timeout = 10

    def log_message(self, *_):
        pass

    def do_POST(self):
        length = self.headers.get("Content-Length", "")
        if (self.path != "/coach" or not length.isdecimal() or len(length) > 9
                or not 0 < int(length) <= REQUEST_LIMIT):
            return self.send_error(400)
        body = self.rfile.read(int(length))
        if len(body) != int(length) or b"\n" in body:
            return self.send_error(400)
        if self.server.pending and not self.server.pending.done():
            return self.reply(409, b'{"error":"practice in progress"}')
        sys.stdout.buffer.write(body + b"\n")
        sys.stdout.buffer.flush()
        # The egress proxy closes idle HTTP streams well before a round
        # ends. Never resubmit a spar when waiting for the same result.
        self.server.pending = reader.submit(sys.stdin.buffer.readline)
        self.server.ticket = "/result/" + uuid.uuid4().hex
        self.reply(202, json.dumps({"ticket": self.server.ticket}).encode())

    def do_GET(self):
        if not self.server.pending or self.path != self.server.ticket:
            return self.send_error(404)
        if not self.server.pending.done():
            return self.reply(202, b"{}")
        reply = self.server.pending.result()
        if reply:
            return self.reply(200, reply)
        self.send_error(503)

    def reply(self, status, reply):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(reply)))
        self.end_headers()
        self.wfile.write(reply)


with ThreadPoolExecutor(max_workers=1) as reader, HTTPServer(("0.0.0.0", 8000), Handler) as server:
    server.pending = None
    print("ready", flush=True)
    server.serve_forever()
