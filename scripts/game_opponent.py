"""Trusted opponent only. Never proxy an agent, credentials, URLs or headers."""
import asyncio
import http.client
import json
import os
import time

from game_offline import docker

MODEL = "deepseek-flash"
LIMIT = 1048576


def request_body(request):
    required = {"messages", "temperature", "max_tokens"}
    if (not isinstance(request, dict) or not required <= request.keys() <= required | {"tools"}
            or type(request["max_tokens"]) is not int or not 1 <= request["max_tokens"] <= 2048
            or request["temperature"] not in (0.2, 0.7)
            or not isinstance(request["messages"], list) or not request["messages"]
            or any(not isinstance(m, dict) or m.get("role") not in {"system", "user", "assistant", "tool"}
                   for m in request["messages"])
            or any(t.get("type") != "function" for t in request.get("tools", []))):
        raise ValueError("invalid opponent request")
    body = json.dumps(dict(request, model=MODEL, thinking={"type": "disabled"}), allow_nan=False).encode()
    if len(body) > LIMIT:
        raise ValueError("oversized opponent request")
    return body


class Opponent:
    def __init__(self, project, image):
        self.project = project
        self.image = image
        self.key = os.environ.get("GAME_OPPONENT_DEEPSEEK_KEY")
        if not self.key:
            raise ValueError("set GAME_OPPONENT_DEEPSEEK_KEY on the trusted host")
        self.connection = None
        self.calls = 0
        self.failed = False
        self.process = None

    def container(self):
        ids = docker("ps", "--no-trunc", "-q", "--filter", "label=com.docker.compose.project=" + self.project,
                     "--filter", "label=com.docker.compose.service=opponent")
        if not ids:
            return None
        info, = json.loads(docker("inspect", ids))
        network, = info["NetworkSettings"]["Networks"].values()
        net, = json.loads(docker("network", "inspect", network["NetworkID"]))
        if (info["Image"] != self.image or not net["Internal"]
                or net["Labels"].get("com.docker.compose.network") != "backend"
                or net["Labels"].get("com.docker.compose.project") != self.project):
            raise RuntimeError("unexpected opponent service")
        return ids

    def decision(self, request):
        body = request_body(request)
        if self.calls >= 4096 or self.failed:
            raise RuntimeError("opponent request budget exhausted")
        self.calls += 1
        # Direct TLS only. No proxy discovery, redirects or configurable endpoint.
        if self.connection is None:
            self.connection = http.client.HTTPSConnection("api.deepseek.com", timeout=85)
        self.connection.request("POST", "/chat/completions", body,
                                {"Authorization": "Bearer " + self.key, "Content-Type": "application/json"})
        response = self.connection.getresponse()
        if response.status != 200:
            raise RuntimeError(f"opponent API status {response.status}")
        msg = json.loads(response.read(LIMIT))["choices"][0]["message"]
        if not msg.get("content") and not msg.get("tool_calls"):
            raise ValueError("empty opponent decision")
        return {"content": msg.get("content") or "", "tool_calls": msg.get("tool_calls") or []}

    async def serve(self):
        deadline = time.monotonic() + 120
        while not (cid := await asyncio.to_thread(self.container)):
            if time.monotonic() >= deadline:
                raise TimeoutError("opponent container missing")
            await asyncio.sleep(.5)
        proc = self.process = await asyncio.create_subprocess_exec(
            "docker", "exec", "-i", cid, "python3", "-u", "/opponent.py",
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, limit=LIMIT)
        if await asyncio.wait_for(proc.stdout.readline(), 15) != b"ready\n":
            raise RuntimeError("opponent failed startup")
        while line := await proc.stdout.readline():
            try:
                reply = await asyncio.wait_for(asyncio.to_thread(self.decision, json.loads(line)), 90)
            except Exception:
                self.failed = True
                proc.stdin.write(b"null\n")
                await proc.stdin.drain()
                raise
            proc.stdin.write(json.dumps(reply).encode() + b"\n")
            await proc.stdin.drain()
        await proc.wait()

    async def close(self):
        if self.connection:
            self.connection.close()
        if self.process and self.process.returncode is None:
            self.process.stdin.close()
            self.process.terminate()
            await self.process.wait()
