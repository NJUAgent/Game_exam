"""Local file transport for the four public Chess calls."""

import http.client
import json
import os
import re
import stat
import time
from pathlib import Path

REQUEST = Path('/run/chess/requests')
REPLY = Path('/run/chess/replies')
ROUTES = {'GET': {'/spec', '/observe', '/status'}, 'POST': {'/submit'}}
MAX_REQUEST = 4096
MAX_REPLY = 1024 * 1024
AUDIT = Path('/run/chess-private/bridge-submit.jsonl')
_pending = set()
_delivered = set()


def audit_submit(body, *, failed):
    if (not isinstance(body, dict) or set(body) != {'action', 'expected_step', 'request_id'}
            or type(body['expected_step']) is not int or not 0 <= body['expected_step'] < 128
            or not isinstance(body['action'], str) or not re.fullmatch(r'[0-9]{1,4}', body['action'])
            or not isinstance(body['request_id'], str) or not 1 <= len(body['request_id']) <= 80):
        return
    key = (body['request_id'], body['expected_step'], body['action'])
    if failed and key not in _pending and key not in _delivered:
        _pending.add(key)
        event = 'transport_error'
    elif not failed and key not in _delivered:
        _pending.discard(key)
        _delivered.add(key)
        event = 'response_available'
    else:
        return
    with AUDIT.open('a', encoding='utf-8') as stream:
        stream.write(json.dumps({**body, 'event': event}, separators=(',', ':')) + '\n')


def audit_observation(payload):
    if not _pending:
        return
    step = json.loads(payload).get('step')
    if type(step) is not int:
        return
    for rid, prior, action in sorted(_pending):
        if prior < step:
            audit_submit({'request_id': rid, 'expected_step': prior, 'action': action}, failed=False)


def publish(path, data):
    temporary = path.with_suffix('.tmp')
    with temporary.open('xb') as stream:
        stream.write(data)
    temporary.replace(path)


def forward(request):
    method, route, body = json.loads(request)
    if (route not in ROUTES.get(method, ()) or
            (method == 'GET' and body is not None) or
            (method == 'POST' and not isinstance(body, dict))):
        return 400, b'{"error":"unsupported Chess request"}'
    payload = None if body is None else json.dumps(body).encode()
    connection = http.client.HTTPConnection('sim', 8000, timeout=3)
    try:
        connection.request(method, route, payload, {'Content-Type': 'application/json'})
        response = connection.getresponse()
        raw = response.read(MAX_REPLY + 1)
        if len(raw) > MAX_REPLY or not 200 <= response.status <= 599:
            raise OSError('invalid Chess response')
        return response.status, raw
    except (OSError, http.client.HTTPException):
        if route == '/submit':
            audit_submit(body, failed=True)
        raise
    finally:
        connection.close()


def serve(requests=REQUEST, replies=REPLY):
    requests.mkdir(parents=True, exist_ok=True)
    replies.mkdir(parents=True, exist_ok=True)
    while True:
        cutoff = time.time() - 90
        for path in replies.iterdir():
            if path.stat().st_mtime < cutoff:
                path.unlink()
        for path in requests.iterdir():
            if not re.fullmatch(r'[0-9a-f]{32}', path.name):
                continue
            try:
                fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
                with os.fdopen(fd, 'rb') as stream:
                    info = os.fstat(stream.fileno())
                    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_mtime < cutoff:
                        continue
                    raw = stream.read(MAX_REQUEST + 1)
                if len(raw) > MAX_REQUEST:
                    status, body = 400, b'{"error":"Chess request too large"}'
                else:
                    try:
                        status, body = forward(raw)
                    except (ValueError, TypeError, RecursionError):
                        status, body = 400, b'{"error":"invalid Chess request"}'
                    except (OSError, http.client.HTTPException):
                        status, body = 503, b'{"error":"Chess simulator unavailable"}'
                target = replies / path.name
                submit = None
                observation = False
                if status == 200:
                    _, route, request = json.loads(raw)
                    if route == '/submit':
                        submit = request
                    observation = route == '/observe'
                try:
                    if not target.exists():
                        publish(target, str(status).encode() + b'\n' + body)
                except OSError:
                    if submit is not None:
                        audit_submit(submit, failed=True)
                    raise
                if submit is not None:
                    audit_submit(submit, failed=False)
                elif observation:
                    audit_observation(body)
            except OSError:
                # Requests are untrusted and may disappear or change during enumeration.
                pass
            finally:
                try:
                    path.unlink(missing_ok=True)
                except OSError:
                    pass
        time.sleep(.02)


if __name__ == '__main__':
    serve()
