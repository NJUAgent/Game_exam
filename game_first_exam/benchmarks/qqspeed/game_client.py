"""Public client. Only the course outline, visible pixels and results."""

import json
import urllib.error
import urllib.request
from pathlib import Path

from service_connection import NotReady, service_urls, wait_for_ready


def files(directory):
    root = Path(directory)
    out = {}
    for p in root.iterdir():
        if p.is_symlink() or not p.is_file():
            raise ValueError("regular files only")
        out[p.name] = (
            p.read_text() if p.name.endswith(".js") else json.loads(p.read_text())
        )
    return out


class GameClient:
    def __init__(self, url=None):
        self.http = urllib.request.build_opener(urllib.request.ProxyHandler({}))

        def probe(base, remaining):
            try:
                with self.http.open(base + "/ready", timeout=min(3, remaining)) as r:
                    return json.load(r)
            except OSError as exc:
                raise NotReady("waiting for practice") from exc

        self.url, _ = wait_for_ready(service_urls(url), probe, timeout=40, interval=0.5)

    def _request(self, op, value=None):
        raw = json.dumps([op, value], allow_nan=False, separators=(",", ":")).encode()
        try:
            with self.http.open(self.url + "/practice", data=raw, timeout=1810) as r:
                return json.load(r)
        except urllib.error.HTTPError as exc:
            raise ValueError(exc.read().decode()) from exc

    def spec(self):
        return self._request("spec")

    def reset(self):
        return self._request("reset")

    def observe(self):
        return self._request("observe")

    def step(self, actions, expected_tick, episode):
        return self._request("step", [episode, expected_tick, actions])

    def run_actions(self, masks):
        """Fast fresh practice. Returns the terminal result without uploading."""
        return self._request("run", {
            "manifest.json": {"mode": "actions", "version": 1},
            "actions.json": list(masks),
        })

    def submit_actions(self, masks):
        return self._request(
            "submit",
            {
                "manifest.json": {"mode": "actions", "version": 1},
                "actions.json": list(masks),
            },
        )

    def run(self, directory="/app/submission"):
        return self._request("run", files(directory))

    def submit(self, directory="/app/submission"):
        return self._request("submit", files(directory))

    def finalize(self, receipt):
        return self._request("finalize", receipt)
