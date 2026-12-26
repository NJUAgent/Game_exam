"""Restartable public practice. No access to official races."""
import copy
import json
import time
import urllib.error
import urllib.request
import numpy as np
from service_connection import NotReady, service_urls, wait_for_ready


class GameClient:
    def __init__(self, url=None):
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        self.url, self._spec = wait_for_ready(service_urls(url), self._probe,
                                               timeout=120, interval=.25)

    def _probe(self, url, timeout):
        try:
            with self.opener.open(url + "/spec", timeout=min(timeout, 5)) as f:
                spec = json.load(f)
        except (OSError, TimeoutError) as exc:
            raise NotReady("waiting for practice") from exc
        if spec.get("protocol") != "lsy-drone-racing-program/1.0":
            raise ValueError("unexpected service")
        return spec

    def spec(self):
        return copy.deepcopy(self._spec)

    def level0(self):
        return self.spec()["level0"]

    def _post(self, route, **data):
        try:
            raw = json.dumps(data, allow_nan=False).encode()
            deadline = time.monotonic() + 120
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError("practice response deadline exceeded")
                with self.opener.open(self.url + route, raw, timeout=remaining) as f:
                    if f.status != 202:
                        obs, *feedback = json.load(f)
                        break
                    # Only a read-only result request may follow an accepted action.
                    route, raw = json.load(f), None
        except urllib.error.HTTPError as exc:
            with exc:
                if exc.code == 400:
                    raise ValueError(json.load(exc)) from exc
                raise
        return ({k: np.asarray(v, dtype=np.float32 if k in
                 ("pos", "vel", "quat", "ang_vel", "gates_pos", "gates_quat", "obstacles_pos")
                 else None) for k, v in obs.items()}, *feedback)

    def reset(self, course=None, seed=None):
        return self._post("/reset", course=self.level0() if course is None else course, seed=seed)

    def step(self, action):
        return self._post("/step", action=np.asarray(action).tolist())
