"""Trusted Windows side of one native, continuously running League game."""
import threading
import time

from instance_schema import digest, validate
from metric_rules import compact, metrics
from windows_backend import KINDS, KEYS, validate_action


class RejectedInput(ValueError):
    """Invalid input before dispatch. Runtime errors must invalidate the episode."""


class Adapter:
    def __init__(self, instance, session):
        self.instance = validate(instance)
        self.session = session
        task = session.task
        if (task.id != instance['env_id']
                or getattr(task, 'execution_time_limit_seconds', 600) != instance['duration_s']
                or getattr(task, 'capture_evaluation_at_deadline', False) is not instance['capture_at_deadline']):
            raise ValueError('native task mismatch')
        self.timer = self.started = self.result = self.error = None
        self.lock = threading.Lock()
        self.steps = 0
        self.stopped = False

    def spec(self):
        return dict(protocol=self.instance['protocol'], instance_sha256=digest(self.instance),
                    task=self.instance['env_id'], actions=sorted(KINDS), keys=sorted(KEYS),
                    duration_s=self.instance['duration_s'], max_steps=self.instance['max_steps'])

    def start(self):
        if self.started is not None:
            raise RuntimeError('no reset')
        self.session.setup()
        self.started = time.monotonic()
        self.timer = threading.Timer(self.instance['duration_s'], self.evaluate)
        self.timer.daemon = True
        self.timer.start()
        self.session.bind()
        return self.observe()

    def evaluate(self):
        # Capture at the native deadline even when no one polls or an input is in flight.
        with self.lock:
            if self.result is not None or self.error is not None:
                return
            self.stopped = True
            try:
                result = compact(self.session.task.evaluate())
                metrics(result, self.instance)
                self.result = result
            except Exception as exc:
                self.error = exc

    def status(self):
        if self.error is not None:
            raise RuntimeError('native scorer failed') from self.error
        if self.started is None:
            return dict(step=0, done=False, running=False, time_left_s=None)
        remaining = max(0, self.started + self.instance['duration_s'] - time.monotonic())
        return dict(step=self.steps, done=self.stopped or not remaining,
                    running=not self.stopped and bool(remaining), time_left_s=remaining)

    def observe(self):
        if self.started is None:
            return self.start()
        if self.status()['done']:
            return self.status()
        png = self.session.capture()
        return dict(self.status(), observation={'image_png_base64': png})

    def step(self, action):
        if self.started is None or self.status()['done']:
            raise RejectedInput('observe before playing or session ended')
        screen = self.session.screen()
        try:
            kind = validate_action(self.session.computer, action, screen)
        except ValueError as exc:
            raise RejectedInput('invalid input') from exc
        if self.status()['done']:
            raise RejectedInput('deadline reached')
        self.steps += 1
        if kind in ('DONE', 'FAIL'):
            self.stopped = True
        else:
            self.session.capture(action)
        if self.steps >= self.instance['max_steps']:
            self.stopped = True
        if self.stopped and not self.instance['capture_at_deadline']:
            self.evaluate()
        return self.status()

    def finish(self):
        if self.started is None:
            raise RuntimeError('no native episode')
        self.stopped = True
        if self.instance['capture_at_deadline']:
            self.timer.join()
        else:
            self.evaluate()
        if self.error is not None or self.result is None:
            raise RuntimeError('native evaluation unavailable') from self.error
        return dict(instance_sha256=digest(self.instance), evaluation=self.result, steps=self.steps)

    def close(self):
        if self.timer is not None:
            self.timer.cancel()
            self.timer.join()
        self.session.close()
