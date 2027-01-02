"""Run one GTAVBench exam episode or launch the standalone GTAGym MCP server."""
import argparse
import base64
import io
import json
import os
import select
import signal
import subprocess
import tempfile
from pathlib import Path

from instance_schema import BENCHMARK, CAPABILITIES, NATIVE_PROTOCOL, SOURCE_COMMIT, validate

MCP_SCRIPT = "scripts/game-mcp/server.mjs"


def mcp_command(source, instance, output, port=4200):
    validate(instance)
    if instance["protocol"] != NATIVE_PROTOCOL:
        raise ValueError("expected standalone MCP configuration")
    catalog = json.loads((source / "tasks/catalog.json").read_text(encoding="utf-8"))
    if not any(entry["id"] == instance["task_id"] for entry in catalog):
        raise ValueError("task ID is outside the frozen GTAVBench catalog")
    if output.exists() or output.is_symlink():
        raise FileExistsError("choose a fresh private GTAGym output directory")
    return [
        "node", "--experimental-transform-types", MCP_SCRIPT,
        "--task", instance["task_id"], "--url", f"http://127.0.0.1:{port}/",
        "--seed", str(instance["seed"]), "--renderer", instance["renderer"],
        "--clock-mode", "stepped", "--output", str(output.resolve()),
    ]


class Adapter:
    """One private upstream browser, one fixed episode. No state queries over the public API."""

    def __init__(self, instance, assets=None):
        validate(instance)
        if instance["protocol"] == NATIVE_PROTOCOL:
            raise ValueError("the standalone MCP profile is not an exam instance")
        self._directory = tempfile.TemporaryDirectory(prefix="gtagym-")
        self._process = None
        self._task = instance["task_id"]
        self._renderer = instance["renderer"]
        self._renderer_name = None
        self._rounds = self._rejected = 0
        self._accepted = None
        try:
            self._process = subprocess.Popen(
                ["node", "--experimental-transform-types", str(Path(__file__).with_name("bridge.mjs").resolve()),
                 self._task, str(instance["seed"]), str(Path(self._directory.name) / "episode"),
                 self._renderer],
                cwd="/opt/gtagym", stdin=subprocess.PIPE, stdout=subprocess.PIPE, start_new_session=True,
            )
            self._snapshot(self._read(660))
            if self._outcome != "active":
                raise RuntimeError("native task ended during startup")
        except BaseException:
            self.close()
            raise

    def _read(self, timeout):
        # One response per request. A missing frame or a crashed session is an infrastructure fault.
        stream = self._process.stdout
        if not select.select([stream], [], [], timeout)[0]:
            raise TimeoutError("GTAGym timed out")
        line = stream.readline(12 * 1024 * 1024)
        if not line.endswith(b"\n"):
            raise RuntimeError("GTAGym session produced no complete frame")
        return json.loads(line)

    def _snapshot(self, data):
        import numpy as np
        from PIL import Image
        from encoding import png

        if data["rounds"] != self._rounds or data["outcome"] not in ("active", "success", "failure", "round_limit"):
            raise RuntimeError("invalid GTAGym transition")
        name = data["renderer_name"]
        if (data["renderer"] != self._renderer or not isinstance(name, str) or not name
                or self._renderer_name not in (None, name)):
            raise RuntimeError("unexpected GTAGym renderer or device change")
        self._renderer_name = name
        with Image.open(io.BytesIO(base64.b64decode(data["image"], validate=True))) as image:
            if image.size != (1280, 720):
                raise RuntimeError("unexpected GTAGym render dimensions")
            self._frame = np.array(image.convert("RGB"))
        self._image = png(self._frame)
        self._digest = data["digest"]
        self._outcome = data["outcome"]

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": dict(CAPABILITIES),
                "action_schema": {"type": "string", "pattern": r"\{.*\}", "max_length": 3500},
                "instructions": ("Read the text objective. " if os.environ.get("GAME_DIRECT_VIEW") == "direct_vlm"
                                 else "Read the objective on the first frame. ")
                                + "Send one gui-actions-v7 JSON object per step."}

    def observe(self):
        return {"image_png_base64": self._image, "accepted": self._accepted, "outcome": self._outcome}

    def step(self, action):
        from contracts import Transition

        if self._outcome != "active":
            raise RuntimeError("native task has ended")
        try:
            parsed = json.loads(action)
            if not isinstance(parsed, dict):
                raise ValueError("expected an action object")
            line = json.dumps(parsed, allow_nan=False).encode() + b"\n"
        except (ValueError, RecursionError):
            data = {"rejected": True}
        else:
            self._process.stdin.write(line)
            self._process.stdin.flush()
            data = self._read(300)
        self._accepted = not data.get("rejected", False)
        if not self._accepted:
            self._rejected += 1
            return Transition(0.0)
        self._rounds += 1
        self._snapshot(data)
        return Transition(float(self.success()), terminated=self._outcome in ("success", "failure"),
                          truncated=self._outcome == "round_limit")

    def fingerprint(self):
        return self._digest

    def frame(self):
        return self._frame.copy()

    def success(self):
        return self._outcome == "success"

    def metrics(self):
        return {"score_100": 100 if self.success() else 0, "task_id": self._task,
                "rounds": self._rounds, "rejections": self._rejected, "outcome": self._outcome,
                "renderer": self._renderer, "renderer_name": self._renderer_name,
                "final_state_sha256": self.fingerprint()}

    def close(self):
        process, self._process = self._process, None
        if process is not None:
            try:
                try:
                    process.stdin.write(b"null\n")
                    process.stdin.close()
                except BrokenPipeError:
                    pass
                process.wait(timeout=20)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
            finally:
                process.stdout.close()
        self._directory.cleanup()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path("/opt/gtagym"))
    parser.add_argument("--port", type=int, default=4200)
    sub = parser.add_subparsers(dest="mode", required=True)
    sub.add_parser("serve")
    sub.add_parser("smoke")
    mcp = sub.add_parser("mcp")
    mcp.add_argument("--task", required=True)
    mcp.add_argument("--seed", type=int, required=True)
    mcp.add_argument("--renderer", choices=("cpu", "gpu"), required=True)
    mcp.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=args.source, text=True).strip()
    if revision != SOURCE_COMMIT:
        parser.error(f"GTAGym requires upstream commit {SOURCE_COMMIT}")
    if args.mode == "serve":
        command = ["node", "scripts/serve-game.mjs", "--port", str(args.port)]
    elif args.mode == "smoke":
        command = ["node", "--experimental-transform-types", "tests/release-browser.mjs"]
    else:
        instance = dict(benchmark=BENCHMARK, protocol=NATIVE_PROTOCOL, source_commit=SOURCE_COMMIT,
                        task_id=args.task, seed=args.seed, renderer=args.renderer)
        command = mcp_command(args.source, instance, args.output, args.port)
    os.chdir(args.source)
    os.execvp(command[0], command)


if __name__ == "__main__":
    main()
