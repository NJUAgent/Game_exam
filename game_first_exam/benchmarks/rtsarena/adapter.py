"""Trusted match driver. A submitted program is data until QuickJS loads it."""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROTOCOL = "rts-arena-program/1.0"
TUNE = [489649, 651919, 108850, 538315, 389516, 229730, 840528, 884622, 372369, 491339]
STYLES = ("rush", "boom", "turtle", "towers")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def instance_digest(path):
    obj = json.loads(path.read_bytes())
    return digest(json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode())


def play(sources, **settings):
    request = dict(settings, sources=sources, python=sys.executable)
    env = {k: v for k, v in os.environ.items() if k in ("PATH", "LANG")}
    p = subprocess.run(
        ["node", "engine.mjs"],
        cwd=ROOT,
        env=env,
        timeout=120,
        input=json.dumps(request),
        text=True,
        stdout=subprocess.PIPE,
        check=True,
    )
    return json.loads(p.stdout)


def valid(source):
    return (
        isinstance(source, str)
        and 0 < len(source.encode()) <= 262144
        and play([source], check=True)["valid"]
    )
