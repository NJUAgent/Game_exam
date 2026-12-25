"""One timed optimization session with a fresh simulator per design."""
import base64
import hashlib
import signal
import time

from contracts import Transition
from encoding import state_hash
from scoring import frontier, scores
from simulation import describe, simulate


class RunTimeout(BaseException):
    """Escape SChem's broad parsing and runtime exception handlers."""


def timeout(signum, frame):
    raise RunTimeout()


class Adapter:
    def __init__(self, instance, assets=None):
        self.cfg = instance
        self.puzzle = describe(instance['env_id'])
        self.designs = {}
        self.pending = b''
        self.last = {'status': 'ready'}
        self.runs = 0
        self.score = 0.
        self.deadline = None

    def spec(self):
        return dict(adapter_version=self.cfg['adapter_version'], capabilities=self.cfg['capabilities'],
                    action_schema=dict(type='string', pattern=r'(?:begin|append):[A-Za-z0-9+/]{1,2400}={0,2}|run:[0-9a-f]{64}',
                                       max_length=2410), puzzle=self.puzzle)

    def observe(self):
        return dict(last=self.last, frontier=sorted(self.designs), buffered=len(self.pending), runs=self.runs)

    def step(self, action):
        if self.deadline is None:
            self.deadline = time.monotonic() + self.cfg['seconds']
        op, data = action.split(':', 1)
        if op == 'begin':
            self.pending = b''
        if op != 'run':
            try:
                part = base64.b64decode(data, validate=True)
                if len(self.pending) + len(part) > 65536:
                    raise ValueError('64 KiB maximum')
                self.pending += part
                self.last = dict(status='buffered')
            except ValueError as exc:
                self.pending = b''
                self.last = dict(status='invalid', error=str(exc))
            return Transition(0.)
        raw, self.pending = self.pending, b''
        if hashlib.sha256(raw).hexdigest() != data:
            self.last = dict(status='invalid', error='Checksum mismatch')
            return Transition(0.)
        self.runs += 1
        try:
            text = raw.decode()
        except UnicodeError:
            self.last = dict(status='invalid', error='Use UTF-8')
            return Transition(0.)
        # The standard server runs one synchronous request on its main thread.
        # Bound work so a looping design cannot prevent the 30s collection hook.
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            self.last = dict(status='expired')
            return Transition(0.)
        previous_handler = signal.signal(signal.SIGALRM, timeout)
        try:
            signal.setitimer(signal.ITIMER_REAL, min(20, remaining))
            self.last = simulate(self.cfg['env_id'], text)
        except RunTimeout:
            self.last = dict(status='failed', error='Simulation time limit')
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
            signal.signal(signal.SIGALRM, previous_handler)
        if time.monotonic() >= self.deadline:
            self.last = dict(status='expired')
        if self.last['status'] != 'solved':
            return Transition(0.)
        self.designs.setdefault(tuple(self.last['score']), text)
        self.designs = {p: self.designs[p] for p in frontier(self.designs)}
        previous = self.score
        self.score = scores(self.designs, self.cfg['archive'])['record_proximity']
        return Transition(self.score - previous)

    def metrics(self):
        return dict(scores(self.designs, self.cfg['archive']), runs=self.runs,
                    designs=[dict(score=list(p), ce=t) for p, t in self.designs.items()])

    def success(self):
        return bool(self.designs)

    def fingerprint(self):
        return state_hash([self.cfg['env_id'], self.puzzle, self.observe(),
                           self.pending.hex(), list(self.designs.values())])

    def frame(self):
        import numpy as np
        from PIL import Image, ImageDraw
        im = Image.new('RGB', (800, 448), '#102231')
        draw = ImageDraw.Draw(im)
        draw.text((32, 22), self.cfg['env_id'], fill='#fafafa', font_size=25)
        draw.text((32, 72), f"Simulations {self.runs}    {self.last['status']}", fill='#71e5ce', font_size=20)
        draw.text((32, 128), 'CYCLES      REACTORS      SYMBOLS', font_size=16)
        for i, point in enumerate(sorted(self.designs)[:9]):
            for j, value in enumerate(point):
                draw.text((32 + 115*j, 160 + i*28), str(value), font_size=18)
            x = 404 + 338*point[0]/max(p[0] for p in self.designs)
            y = 372 - 220*point[2]/max(1, max(p[2] for p in self.designs))
            draw.ellipse((x, y, x+10, y+10), fill='#fabb61')
        draw.text((405, 400), 'Cycles (x) / Symbols (y)', font_size=15)
        return np.asarray(im)

    def close(self):
        pass
