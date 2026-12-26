"""The simulator sends one native view at a time over its private dispatcher socket."""
import hashlib
import json
from pathlib import Path
import socket


class PolicyFailure(Exception):
    """The author submitted an invalid policy or exceeded a role execution limit."""


class Roles:
    def __init__(self):
        self.source = self.digest = None
        self.started = False

    def install(self, source):
        if not isinstance(source, str) or not 0 < len(source.encode()) <= 8192:
            raise ValueError('policy must contain 1..8192 UTF-8 bytes')
        if self.started or (self.source is not None and self.source != source):
            raise ValueError('policy already sealed')
        self.source = source
        self.digest = hashlib.sha256(source.encode()).hexdigest()

    def actions(self, observations, arrivals):
        if self.source is None:
            raise PolicyFailure('no policy submitted')
        first = not self.started
        self.started = True
        actions = []
        for index, (view, arrived) in enumerate(zip(observations, arrivals, strict=True)):
            if arrived is not None:
                actions.append(0)
                continue
            request = {'role': index, 'view': view.tolist()}
            if first:
                request['source'] = self.source
            reply = dispatch(request)
            if reply == {'policy_failed': True}:
                raise PolicyFailure('role policy failed')
            action = reply['action']
            if type(action) is not int or action not in range(5):
                raise RuntimeError('invalid worker response')
            actions.append(action)
        return actions


def dispatch(request):
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(30)
        sock.connect(str(Path('/roles/dispatch.sock')))
        sock.sendall(json.dumps(request).encode() + b'\n')
        with sock.makefile('rb') as stream:
            return json.loads(stream.readline(128))
