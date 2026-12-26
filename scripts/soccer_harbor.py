"""Harbor records for a single Soccer Arena slot. Scores belong to the external series."""
import asyncio
import hashlib
import http.client
import json
import os
import socket
import subprocess
from contextlib import closing
from pathlib import Path

import game_network
from game_evidence import (delivery_record, finished_job, network_record, read_job, read_result,
                           require_finished_trial)
from game_harbor import report_inputs
from game_reports import output_collected
from task_conventions import task_toml
from write_task_results import not_a_result


def harbor_env():
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join(filter(None, (str(Path(__file__).resolve().parent), env.get("PYTHONPATH"))))
    return env


def trial_record(job, task_name, task_digest):
    """Accept only complete, independently verified trials bound to this task."""
    native = finished_job(job, 1)
    config, _, attempts = read_job(job)
    if len(attempts) != 1:
        raise ValueError("expected one completed Harbor trial")
    [(trial, plan)] = attempts.items()
    directory = job / trial
    path = directory / "result.json"
    raw = json.loads(path.read_bytes())
    result, issue = read_result(path, raw, plan)
    require_finished_trial(result, str(native.id))
    if (issue or plan.task.name != task_name or not output_collected(directory)
            or any(e.exception_type != "AgentTimeoutError" for e in result.recorded_exceptions())):
        raise ValueError(f"unusable Harbor trial: {trial}")
    evidence = json.loads((job / "soccer-harbor.json").read_bytes())
    instruction = delivery_record(plan.task.path, task_toml(plan.task.path), config)
    if instruction != evidence["instructions"][task_name] or instruction["exam_digest"] != task_digest:
        raise ValueError("Harbor instruction differs from delivered prompt")
    network = network_record(plan, evidence["network"][trial], inference_host=evidence["inference_host"],
                             require_isolation=True)
    if not network or network["unknown_model_hosts"] or evidence["bridge_error"]:
        raise ValueError("missing or invalid Harbor isolation or live transport")
    verifier = directory / "verifier"
    reward = json.loads((verifier / "reward.json").read_bytes())
    limits = json.loads((verifier / "resource_limits.json").read_bytes())
    if (not_a_result(directory, raw, reward) or reward != result.verifier_result.rewards
            or reward.get("resource_monitor_missing") != 0 or reward.get("resource_step_error")
            or limits.get("enforced") not in (0, 1) or limits["enforced"] != reward.get("resource_enforced")
            or limits.get("record_problems") != [] or not limits.get("monitor", {}).get("n_samples")
            or limits.get("limits") != json.loads((plan.task.path / "tests/rcb_limits.json").read_bytes())):
        raise ValueError("invalid verifier or resource evidence")
    submission = verifier / "submission.json"
    record = json.loads(submission.read_bytes())
    if (record["instance_sha256"] != file_digest(plan.task.path / "tests/instance.json")
            or record["status"] not in ("sealed", "no_entry", "live")
            or (record["status"] == "live") != task_name.endswith("-realtime")
            or (record["status"] == "live" and reward.get("session_collected") != 1)
            or (record["status"] != "live" and reward.get("submission_received") != int(record["status"] == "sealed"))):
        raise ValueError("verifier evidence does not match task")
    if record["status"] == "sealed":
        artifact = directory / "artifacts/app/output/submission/brain.js"
        if any(file_digest(path) != record["source_sha256"] for path in (artifact, verifier / "brain.js")):
            raise ValueError("sealed submission digest differs")
    return dict(record, trial=trial, task=task_name, job=str(job), evidence=str(submission),
                agent=instruction["agent_id"], monitor="recorded", task_digest=task_digest,
                resource_enforced=reward["resource_enforced"], samples=limits["monitor"]["n_samples"])


def file_digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


# The untrusted peer runs inside the agent's existing container. Docker exec
# streams are its entire transport. No bind mount, TCP port or Docker API.
_PEER = """
import http.server, json, pathlib, socketserver, sys
class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        size = int(self.headers.get("Content-Length", 0))
        if not 0 <= size <= 400000:
            return self.send_error(413)
        data = self.rfile.read(size).decode()
        print(json.dumps([self.command, self.path, data], ensure_ascii=False), flush=True)
        reply = sys.stdin.buffer.readline()
        self.send_response(200)
        self.end_headers()
        self.wfile.write(reply)
    do_POST = do_GET

root = pathlib.Path("/run/soccer-live")
root.mkdir(exist_ok=True)
with socketserver.UnixStreamServer(str(root / "arena.sock"), Handler) as server:
    print("ready", flush=True)
    server.serve_forever()
"""


def exchange(directory, request):
    """An untrusted line can only address this player's four API operations."""
    method, path, body = json.loads(request)
    if ((method, path) not in (("GET", "/brain"), ("GET", "/status"), ("GET", "/digest"), ("POST", "/brain"))
            or not isinstance(body, str) or len(body.encode()) > 400000 or (method == "GET" and body)):
        raise ValueError("invalid arena request")
    with closing(http.client.HTTPConnection("arena", timeout=30)) as conn:
        conn.sock = socket.socket(socket.AF_UNIX)
        conn.sock.settimeout(30)
        try:
            conn.sock.connect(str(directory / "arena.sock"))
            conn.request(method, path, body=body.encode(), headers={"Content-Type": "application/json"})
            return conn.getresponse().read()
        except (OSError, http.client.HTTPException):
            if (directory / "final.json").is_file():
                if path == "/status":
                    return (directory / "final.json").read_bytes()
                return b'{"error":"match finished"}'
            raise


class SoccerRecords:
    async def on_job_start(self, job):
        mode, instructions, _ = await report_inputs(job.config)
        if mode != "restricted" or len(instructions) != 1:
            raise ValueError("use one restricted Soccer Arena trial per job")
        self.job = Path(job.job_dir)
        self.record = dict(instructions=instructions, network={}, bridge_error=None,
                           inference_host=game_network.inferred_model_host(job.config.agents[0]))
        game_network.phase_records.set((self.job.resolve(), self.record["network"]))
        if next(iter(instructions)).endswith("-realtime"):
            self.socket_dir = Path(os.environ["SOCCER_SOCKET_DIR"])
            self.relay = None
            job.on_agent_started(self.kickoff)
            job.on_agent_ended(self.end)

    async def kickoff(self, event):
        ids = (await asyncio.to_thread(
            subprocess.check_output,
            ["docker", "ps", "-q", "--filter", "label=com.docker.compose.project=" + event.trial_name.lower() + "__env",
             "--filter", "label=com.docker.compose.service=main"], text=True, timeout=30)).split()
        if len(ids) != 1:
            raise RuntimeError("expected one agent container")
        self.proc = await asyncio.create_subprocess_exec(
            "docker", "exec", "-i", ids[0], "python3", "-I", "-u", "-c", _PEER,
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, limit=900000)
        if await asyncio.wait_for(self.proc.stdout.readline(), 30) != b"ready\n":
            raise RuntimeError("live client did not start")
        self.record["bridge_error"] = "missing agent end"
        self.relay = asyncio.create_task(self.serve())
        Path(os.environ["SOCCER_KICKOFF_FILE"]).touch(exist_ok=False)

    async def serve(self):
        while line := await self.proc.stdout.readline():
            try:
                reply = await asyncio.to_thread(exchange, self.socket_dir, line)
            except (ValueError, TypeError, RecursionError):
                reply = b'{"error":"invalid request"}'
            self.proc.stdin.write(reply + b"\n")
            await self.proc.stdin.drain()
        raise RuntimeError("live client disconnected")

    async def end(self, event):
        Path(os.environ["SOCCER_AGENT_END_FILE"]).touch(exist_ok=False)
        if self.relay:
            self.relay.cancel()
            try:
                await self.relay
            except asyncio.CancelledError:
                self.record["bridge_error"] = None
            except Exception as exc:
                self.record["bridge_error"] = type(exc).__name__
        if hasattr(self, "proc") and self.proc.returncode is None:
            self.proc.kill()
            await self.proc.wait()

    async def on_job_end(self, result):
        game_network.phase_records.set(None)
        (self.job / "soccer-harbor.json").write_text(json.dumps(self.record, indent=2) + "\n")
