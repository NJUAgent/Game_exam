"""Prepare one trial from the original OpenTTD-Bench server and client payloads."""
import argparse
import importlib
import secrets
import subprocess
import sys
from pathlib import Path

from instance_schema import BENCHMARK, NATIVE_PROTOCOL, SOURCE_COMMIT, validate


def prepare(source, instance, output):
    validate(instance)
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source, text=True).strip()
    if revision != SOURCE_COMMIT:
        raise ValueError(f"OpenTTD-Bench requires upstream commit {SOURCE_COMMIT}")
    scenario = instance["scenario"]
    if not (source / "openttd_bench/tasks" / f"{scenario}.py").is_file():
        raise ValueError("scenario is missing from the pinned upstream checkout")
    sys.path.insert(0, str(source.resolve()))
    from openttd_bench.payload import build_client_payload, build_server_payload, extract_payload

    spec = importlib.import_module(f"openttd_bench.tasks.{scenario}").spec(instance["seed"])
    world = spec.world()
    seat_tokens = [secrets.token_hex(16) for _ in range(world["llm_seats"])]
    seats = {"tokens": {token: seat for seat, token in enumerate(seat_tokens)}, "admin": secrets.token_hex(16)}
    server = build_server_payload(spec, seats, world)
    client = build_client_payload(spec)
    output.mkdir(mode=0o700)
    extract_payload(server, output / "server")
    extract_payload(client, output / "public")
    # The operator mounts only the selected seat token and the public client into an agent.
    for seat, token in enumerate(seat_tokens, 1):
        token_file = output / f"seat-{seat}.token"
        token_file.touch(mode=0o600, exist_ok=False)
        token_file.write_text(token + "\n", encoding="ascii")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--scenario", required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    instance = dict(benchmark=BENCHMARK, protocol=NATIVE_PROTOCOL, source_commit=SOURCE_COMMIT,
                    scenario=args.scenario, seed=args.seed)
    prepare(args.source, instance, args.output)


class Adapter:
    """One sealed native game per standard episode, with no extra company action cap."""

    def __init__(self, instance, assets=None):
        import json
        import time
        from config_schema import validate_instance
        import rail_native

        validate_instance(instance)
        self.instance = instance
        self._result = None
        self._engine = subprocess.Popen([sys.executable, "/opt/openttd/adapter.py", "boot"])
        try:
            for _ in range(300):
                if not self.alive():
                    raise RuntimeError("OpenTTD exited before startup")
                if rail_native.READY.exists():
                    rail_native.main("ready")
                    self._map = json.loads(Path("/evidence/towns.json").read_bytes())["sha256"]
                    return
                time.sleep(1)
            raise TimeoutError("OpenTTD did not start")
        except BaseException:
            self.close()
            raise

    def alive(self):
        return self._engine.poll() is None

    def spec(self):
        return {"adapter_version": self.instance["adapter_version"],
                "capabilities": self.instance["capabilities"],
                "action_schema": {"type": "string", "enum": ["settle"]},
                "actions": "Company commands use ottd. Only the trusted collector can settle."}

    def observe(self):
        return {"settled": self._result is not None}

    def step(self, action):
        import json
        import rail_native
        from contracts import Transition
        from metric_rules import score_snapshot

        if action != "settle" or self._result is not None:
            raise ValueError("Expected one collection request")
        rail_native.main("collect")
        evidence = json.loads(Path("/evidence/final.json").read_bytes())
        self._result = score_snapshot(self.instance["native"], evidence)
        return Transition(self._result["exam_score"], terminated=True)

    def fingerprint(self):
        if self._result is None:
            return self._map
        from hashlib import sha256
        return sha256(Path("/evidence/final.json").read_bytes()).hexdigest()

    def success(self):
        return bool(self.metrics()["success"])

    def metrics(self):
        if self._result is None:
            raise ValueError("No accounting snapshot")
        return dict(self._result)

    def frame(self):
        # A native save is rendered by the verifier after the accounting snapshot.
        return None

    def close(self):
        if self.alive():
            self._engine.terminate()
            try:
                self._engine.wait(timeout=15)
            except subprocess.TimeoutExpired:
                self._engine.kill()
                self._engine.wait()


if __name__ == "__main__":
    main()
