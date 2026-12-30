"""Use status(), practice(...) and submit() from /app."""

import json
import urllib.request
import uuid
from pathlib import Path
from service_connection import NotReady, service_urls, wait_for_ready

http = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def probe(url, remaining):
    try:
        with http.open(url + "/status", timeout=min(3, remaining)) as f:
            return json.load(f)
    except OSError as e:
        raise NotReady(str(e)) from e


def call(op, path, request_id, **kw):
    url, status = wait_for_ready(service_urls(), probe, timeout=60, interval=0.25)
    if op == "status":
        return status
    body = dict(
        kw,
        source=Path(path).read_bytes().decode(),
        request_id=request_id or uuid.uuid4().hex,
    )
    try:
        with http.open(url + "/" + op, json.dumps(body).encode(), timeout=150) as f:
            return json.load(f)
    except urllib.error.HTTPError as e:
        raise ValueError(e.read().decode()) from e


def status():
    return call("status", None, None)


def submit(path="/app/output/controller.js", request_id=None):
    return call("submit", path, request_id)


def practice(
    seed,
    bot="idle",
    seat=1,
    limit=15000,
    paired=False,
    path="/app/output/controller.js",
    request_id=None,
):
    return call(
        "practice",
        path,
        request_id,
        seed=seed,
        bot=bot,
        seat=seat,
        limit=limit,
        paired=paired,
    )
