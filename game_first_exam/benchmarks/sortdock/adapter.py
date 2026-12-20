from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess

from contracts import Capabilities, Transition
from encoding import state_hash
from metric_rules import ACTIONS, DOCKS, SHIFTS, TARGETS, qualifies, survey_status, violation
from runtime_files import validate
from spectator import draw


class Adapter:
    def __init__(self, instance, assets=None):
        self.family = instance["family"]
        self.limit = instance["max_steps"]
        self.level = TARGETS[self.family][:2]
        self.shift = SHIFTS.get(self.family)
        self.steps = 0
        self.survey = []
        self.needs_survey = self.level[1] >= 4
        self.inspected, self.ready = [0], not self.needs_survey
        self.history = state_hash([self.family, instance["seed"]])
        self.page = validate(Path(os.environ.get("SORTDOCK_PATH", "/opt/sortdock")))
        self._start()

    def _start(self):
        params = (*self.level, self.shift is not None)
        self.proc = subprocess.Popen(
            ["node", str(Path(__file__).with_name("sort.cjs")), str(self.page), json.dumps(params)],
            text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        try:
            self.state = json.loads(self.proc.stdout.readline())
            if self.shift:
                rows = self.state.pop("manifest")
                if ("".join(str(row[1]) for row in rows) != self.shift.racks
                        or "".join(row[3][0] for row in rows) != self.shift.docks
                        or len(rows) != len(self.shift.windows)):
                    raise ValueError("Unexpected native order stream")
                self.ids = {row[0]: i for i, row in enumerate(rows)}
                columns = 1 if self.needs_survey else 3
                self.plan = {
                    "manifest": [row[:columns] + list(window) for row, window in zip(rows, self.shift.windows)],
                    "switch_limit": self.shift.switch_limit,
                    "dock_gap": dict(zip(DOCKS, self.shift.gaps)),
                    "closures": [list(c) for c in self.shift.closures],
                }
                if self.needs_survey:
                    self.plan.update(
                        run_limit=self.shift.run_limit,
                        cleanup=[list(rule) for rule in self.shift.cleanup],
                    )
                self.state.update(switches=0, deliveries=[])
        except Exception:
            self.close()
            raise

    def spec(self):
        return {"adapter_version": "1.0.0", "capabilities": Capabilities(False, "enum").to_dict(),
                "action_schema": {"type": "string", "enum": list(ACTIONS)}}

    def success(self):
        return qualifies(self.state, self.family)

    def finished(self):
        return self.state["seconds"] == 0 or self.state["done"] == self.state["total"]

    def observe(self):
        status = "WIN" if self.success() else ("LOSS" if self.finished() else "PLAY")
        view = {**self.state, "status": status}
        if self.needs_survey:
            view.update(phase="dispatch" if self.ready else "survey",
                        inspected=self.inspected, dispatch_step=self.steps - len(self.survey))
        if not self.ready:
            view["orders"] = []
        elif self.shift:
            view.update(self.plan)
            view["violation"] = violation(self.shift, view["switches"], view["deliveries"])
        return deepcopy(view)

    def step(self, action):
        if (type(action) is not str or action not in ACTIONS or self.finished()
                or self.steps >= self.limit):
            raise ValueError("Invalid input or closed episode")
        self.steps += 1
        self.history = state_hash([self.history, action])
        if not self.ready:
            self.survey.append(action)
            self.inspected, self.ready = survey_status(self.survey)
            if action.startswith("rack"):
                print("inspect" + action[4:], file=self.proc.stdin, flush=True)
                self.state = json.loads(self.proc.stdout.readline())
                self.state.update(switches=0, deliveries=[])
            return Transition(0, False)
        print(action, file=self.proc.stdin, flush=True)
        previous = self.state
        self.state = json.loads(self.proc.stdout.readline())
        if self.shift:
            self.state["switches"] = previous["switches"] + int(previous["rack"] != self.state["rack"])
            log = previous["deliveries"]
            if self.state["done"] > previous["done"]:
                log = log + [[self.ids[previous["held"]], self.steps - len(self.survey)]]
            self.state["deliveries"] = log
        return Transition(int(self.success()), self.finished())

    def metrics(self):
        keys = ["done", "total", "score", "seconds"]
        if self.shift:
            keys.extend(["switches", "deliveries"])
        data = {"family": self.family, "win": int(self.success()), **{k: self.state[k] for k in keys}}
        if self.needs_survey:
            data["survey"] = self.survey
        return deepcopy(data)

    def fingerprint(self):
        parts = [self.history, self.steps, self.level, self.state]
        if self.shift:
            parts.append(self.plan)
        if self.needs_survey:
            parts.append(self.survey)
        return state_hash(parts)

    def frame(self):
        return draw(self.observe(), self.family, self.steps, self.limit)

    def close(self):
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=3)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        self.proc.stdout.close()
