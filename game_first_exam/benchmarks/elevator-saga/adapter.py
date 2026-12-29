"""Run a single trusted native Elevator Saga world with bounded route commands."""
import copy
import json
import os
import re
import select
import subprocess
from pathlib import Path

from contracts import Transition
from instance_schema import CAPABILITIES, CHALLENGES
from metric_rules import dispatch_score
from server import digest


class Adapter:
    def __init__(self, instance, assets):
        self.instance = instance
        _, self.floors, self.cars, self.goal, self.limit_metric, self.limit = CHALLENGES[instance["family"]]
        floor = "(?:" + "|".join(map(str, range(self.floors))) + ")"
        command = rf"(?:-|[01]{{2}}:(?:{floor}(?:,{floor}){{0,{self.floors - 1}}})?)"
        self.pattern = command + rf"(?:;{command}){{{self.cars - 1}}}"
        native = os.environ.get("ELEVATOR_SAGA_NATIVE", str(Path(assets) / "native"))
        self.process = subprocess.Popen(
            ["node", str(Path(__file__).with_name("engine.js")), native,
             str(instance["challenge"]), str(instance["seed"])],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8",
        )
        try:
            self._read()
            obs = self.state["observation"]
            if len(obs["floors"]) != self.floors or len(obs["elevators"]) != self.cars:
                raise ValueError("native challenge layout differs from the frozen profile")
        except Exception:
            self.close()
            raise

    def _read(self):
        if not select.select([self.process.stdout], [], [], 5)[0]:
            raise TimeoutError("Elevator Saga engine did not respond")
        line = self.process.stdout.readline()
        if not line:
            raise RuntimeError("Elevator Saga engine exited")
        self.state = json.loads(line)

    def spec(self):
        return {
            "action_schema": {"type": "string", "pattern": self.pattern, "max_length": 512},
            "adapter_version": self.instance["adapter_version"],
            "capabilities": CAPABILITIES.copy(),
            "challenge": {"target": self.goal, "limit_metric": self.limit_metric, "limit": self.limit},
            "seconds_per_step": 0.25,
        }

    def observe(self):
        return copy.deepcopy(self.state["observation"])

    def step(self, action):
        if re.fullmatch(self.pattern, action) is None:
            raise ValueError("invalid elevator route command")
        before = self.state["observation"]
        if before["outcome"] != "running":
            raise ValueError("episode closed")
        self.process.stdin.write(action + "\n")
        self.process.stdin.flush()
        self._read()
        after = self.state["observation"]
        return Transition(after["transported"] - before["transported"], after["outcome"] != "running", False)

    def metrics(self):
        obs = self.state["observation"]
        metrics = {key: obs[key] for key in
                   ("simulated_seconds", "transported", "moves", "max_wait_s", "avg_wait_s")}
        won = self.success()
        metrics["native_completion"] = int(won)
        metrics["dispatch_score"] = dispatch_score(
            self.instance["family"], obs["transported"], self.goal, won, obs["avg_wait_s"],
        )
        return metrics

    def success(self):
        return self.state["observation"]["outcome"] == "won"

    def fingerprint(self):
        return digest(self.state)

    def frame(self):
        # The action trace can be played back with the upstream browser presenters.
        return None

    def close(self):
        self.process.terminate()
        self.process.wait()
        self.process.stdin.close()
        self.process.stdout.close()
