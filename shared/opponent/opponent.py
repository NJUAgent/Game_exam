"""Private, synchronous sim-to-opponent RPC. No credentials or internet routes."""
import http.client
import json
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

LIMIT = 1048576


def complete(messages, *, temperature=0.2, max_tokens=8, tools=None):
    conn = http.client.HTTPConnection("opponent", 8091, timeout=100)
    payload = dict(messages=messages, temperature=temperature, max_tokens=max_tokens)
    if tools:
        payload["tools"] = tools
    try:
        conn.request("POST", "/decision", json.dumps(payload).encode())
        reply = conn.getresponse()
        if reply.status != 200:
            raise RuntimeError("remote opponent unavailable")
        return json.loads(reply.read(LIMIT))
    finally:
        conn.close()


class Decision(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        self.connection.settimeout(100)
        size = int(self.headers.get("Content-Length", "0"))
        if self.path != "/decision" or not 0 < size < LIMIT:
            self.send_error(400)
            return
        # Serialize one decision at a time over a private, host-initiated exec.
        request = json.loads(self.rfile.read(size))
        print(json.dumps(request), flush=True)
        reply = sys.stdin.buffer.readline(LIMIT)
        if not reply or reply == b"null\n":
            self.send_error(502)
            return
        self.send_response(200)
        self.end_headers()
        self.wfile.write(reply)


if __name__ == "__main__":
    with HTTPServer(("0.0.0.0", 8091), Decision) as server:
        print("ready", flush=True)
        server.serve_forever()
