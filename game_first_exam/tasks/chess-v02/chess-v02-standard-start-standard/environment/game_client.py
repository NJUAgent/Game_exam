"""Chess GameClient with local IPC and the shared public API."""

import io
import json
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from _game_client import GameClient as SharedGameClient


class LocalTransport:
    def open(self, request, timeout):
        if isinstance(request, str):
            request = urllib.request.Request(request)
        route = request.selector
        body = None if request.data is None else json.loads(request.data)
        key = uuid.uuid4().hex
        requests = Path('/run/chess/requests')
        reply = Path('/run/chess/replies') / key
        staged = requests / (key + '.tmp')
        pending = requests / key
        deadline = time.monotonic() + timeout
        try:
            with staged.open('xb') as stream:
                stream.write(json.dumps([request.get_method(), route, body]).encode())
            staged.replace(pending)
            while time.monotonic() < deadline:
                try:
                    header, payload = reply.read_bytes().split(b'\n', 1)
                except FileNotFoundError:
                    time.sleep(.02)
                    continue
                status = int(header)
                if not 200 <= status < 300:
                    raise urllib.error.HTTPError(request.full_url, status, 'Chess IPC', {}, io.BytesIO(payload))
                return io.BytesIO(payload)
            raise TimeoutError('Chess IPC timed out')
        except FileNotFoundError as exc:
            raise urllib.error.URLError('Chess IPC unavailable') from exc
        finally:
            staged.unlink(missing_ok=True)
            pending.unlink(missing_ok=True)


class GameClient(SharedGameClient):
    def __init__(self, *, startup_timeout=60.0, request_timeout=30.0, poll_interval=.25):
        super().__init__('http://chess-ipc.invalid', startup_timeout=startup_timeout,
                         request_timeout=request_timeout, poll_interval=poll_interval)
        self.opener = LocalTransport()
