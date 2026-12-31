"""One isolated Linux sidecar per external realtime episode."""
import json
import os
from pathlib import Path
import signal
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

from instance_schema import canonical, digest, validate
from metric_rules import metrics


class Live:
    def __init__(self, instance, output, path, budget):
        self.instance = validate(instance)
        self.output = output
        output.mkdir(parents=True, exist_ok=True)
        self.started = None
        self.budget = budget
        self.steps = self.invalid = 0
        self.requests = {}
        self.failed = False
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.settimeout(680)
        self.sock.connect(str(path))
        self.stream = self.sock.makefile('rb')
        self.spec = self.call('spec')
        if self.spec['instance_sha256'] != digest(instance) or self.spec['protocol'] != instance['protocol']:
            raise RuntimeError('backend identity mismatch')
        self.event({'event': 'start', 'instance_sha256': digest(instance)})

    def event(self, record):
        with (self.output / 'episode.jsonl').open('ab') as f:
            f.write(canonical(dict(record, utc_s=time.time())) + b'\n')

    def call(self, op, **params):
        if self.failed:
            raise RuntimeError('host disconnected')
        try:
            data = dict(op=op, instance_sha256=digest(self.instance), **params)
            self.sock.sendall(canonical(data) + b'\n')
            raw = self.stream.readline(32 << 20)
            if not raw.endswith(b'\n'):
                raise RuntimeError('lost native host')
            return json.loads(raw)
        except Exception as exc:
            self.failed = True
            raise RuntimeError('native transport failure') from exc

    def request(self, op, body=None):
        if self.started is None:
            self.started = time.monotonic()
        if time.monotonic() - self.started >= self.budget:
            raise ValueError('budget expired')
        if op == 'spec':
            return self.spec
        if op in ('observe', 'status'):
            return self.call(op)
        if op != 'submit' or not isinstance(body, dict) or set(body) != {'request_id', 'expected_step', 'action'}:
            raise ValueError('invalid request')
        rid, step = body['request_id'], body['expected_step']
        if not isinstance(rid, str) or not 1 <= len(rid) <= 80 or type(step) is not int:
            raise ValueError('invalid sequence')
        encoded = canonical(body)
        if len(encoded) > 4096:
            raise ValueError('oversized action')
        if rid in self.requests:
            original, reply = self.requests[rid]
            if original != encoded:
                raise ValueError('request id conflict')
            return reply
        if step != self.steps or self.steps >= self.instance['max_steps']:
            raise ValueError('stale step or exhausted')
        reply = self.call('step', action=body['action'])
        if reply.get('invalid_action'):
            self.invalid += 1
            raise ValueError('rejected native action')
        if reply['step'] != step + 1:
            self.failed = True
            raise RuntimeError('desynchronized')
        self.steps += 1
        self.event(dict(event='step', step=self.steps, action=body['action']))
        self.requests[rid] = encoded, reply
        return reply

    def seal(self):
        final = dict(instance_sha256=digest(self.instance), steps=self.steps,
                     invalid_actions=self.invalid, finalized=True, result_valid=False,
                     reason='environment_error', error_category='environment')
        try:
            reply = self.call('finish')
            if reply['instance_sha256'] != final['instance_sha256'] or reply['steps'] != self.steps:
                raise ValueError('unbound native result')
            evaluation = reply['evaluation']
            native = metrics(evaluation, self.instance)
            final.update(result_valid=True, reason=evaluation['reason'], error_category=None,
                         elapsed_seconds=evaluation['execution_time_seconds'], metrics=native,
                         evaluation=evaluation, success=evaluation['success'])
        except Exception as exc:
            self.event(dict(event='environment_error', error=type(exc).__name__))
        finally:
            self.stream.close()
            self.sock.close()
        (self.output / 'final.json').write_bytes(canonical(final))
        (self.output / 'collection.ready').touch()
        return final


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def log_message(self, *_):
        pass

    def handle_request(self, post):
        live = self.server.live
        try:
            if post:
                length = int(self.headers.get('Content-Length', '0'))
                if self.path != '/submit' or not 0 < length <= 4096:
                    raise ValueError()
                result = live.request('submit', json.loads(self.rfile.read(length)))
            elif self.path in ('/spec', '/observe', '/status'):
                result = live.request(self.path[1:])
            else:
                raise ValueError()
            code, data = 200, canonical(result)
        except (ValueError, TypeError, RecursionError):
            code, data = 400, b'{"error":"invalid request"}'
        except Exception:
            live.failed = True
            code, data = 503, b'{"error":"backend unavailable"}'
        self.send_response(code)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        self.handle_request(False)

    def do_POST(self):
        self.handle_request(True)


def main():
    output = Path('/data')
    instance = json.loads(Path('/srv/instance.json').read_text())
    live = Live(instance, output, '/run/game/game.sock', float(os.environ['RCB_WALL_CLOCK_S']))
    stop = threading.Event()
    with HTTPServer(('0.0.0.0', 8000), Handler) as http:
        http.live = live
        http.timeout = .2
        for sig in (signal.SIGUSR1, signal.SIGTERM):
            signal.signal(sig, lambda *_: stop.set())
        (output / 'server.pid').write_text(str(os.getpid()))
        while not stop.is_set():
            http.handle_request()
        live.seal()
        # Harbor collects from a running sidecar.
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
        signal.pause()


if __name__ == '__main__':
    main()
