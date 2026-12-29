"""Run one BurrTools assembly through native slide and turn checks."""
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from contracts import Transition
from encoding import state_hash
from instance_schema import TURNING_PROFILE
from metric_rules import separation_score

IDS = r"(?:[0-9]|1[0-2])(?:,(?:[0-9]|1[0-2])){0,11}"
DIRECTION = r"[+-][XYZ]"
ACTION = rf"(?:slide {IDS} {DIRECTION} (?:[1-9]|[12][0-9]|3[012])|split {IDS} {DIRECTION})"
PIVOT = r"-?[0-9]{1,5}"
NUMBER = r"-?[0-9]{1,3}(?:\.[0-9]{1,16})?(?:e[+-]?[0-9]{1,2})?"
TURN = rf"(?:turn|counterturn) {IDS} {DIRECTION} {PIVOT} {PIVOT}(?: {NUMBER},{NUMBER},{NUMBER}){{0,32}}"
TURN_LIMIT = 1000
TURN_LENGTH = 2304
CHECK_LIMIT = 2000
INSTALL = Path("/opt/burr-tools")
NO_BLOCKER = 32000


class Adapter:
    def __init__(self, instance, assets):
        self.instance = instance
        self.tmp = TemporaryDirectory()
        self.svg = Path(self.tmp.name) / "frame.svg"
        try:
            self.native = subprocess.Popen(
                [str(INSTALL / "burr-bridge"), str(INSTALL / f"{instance['puzzle']}.xmpuzzle"), str(self.svg)],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8",
            )
            pieces = json.loads(self._read())
            if len(pieces) != instance["piece_count"]:
                raise ValueError("unexpected native piece count")
        except BaseException:
            self.close()
            raise
        self.voxels = [piece["voxels"] for piece in pieces]
        self.origins = [piece["origin"] for piece in pieces]
        self.groups = [list(range(len(pieces)))]
        self.moves = 0
        self.last_action = None
        self.turn_feedback = None
        self.picture = None

    def _read(self):
        response = self.native.stdout.readline()
        if not response:
            raise RuntimeError("BurrTools bridge exited before replying")
        return response

    def _command(self, command):
        self.native.stdin.write(command + "\n")
        self.native.stdin.flush()
        return self._read().strip()

    def spec(self):
        turns = self.instance["observation_profile"] == TURNING_PROFILE
        spec = {
            "adapter_version": self.instance["adapter_version"],
            "capabilities": self.instance["capabilities"],
            "action_schema": {"type": "string", "pattern": f"(?:{ACTION}|{TURN})" if turns else ACTION,
                               "max_length": TURN_LENGTH if turns else 64},
        }
        if turns:
            spec["path_check"] = {"max_checks": CHECK_LIMIT, "action_schema": {
                "type": "string", "pattern": TURN, "max_length": TURN_LENGTH}}
        return spec

    def observe(self):
        view = {"voxels": self.voxels, "origins": self.origins, "groups": self.groups,
                "moves": self.moves, "last_action": self.last_action, "solved": self.success()}
        if self.turn_feedback is not None:
            view["turn_feedback"] = self.turn_feedback
        return deepcopy(view)

    def _selection(self, action):
        op, ids, direction, *distance = action.split()
        moving = set(map(int, ids.split(",")))
        group = next((g for g in self.groups if moving < set(g)), None)
        if group is None or len(moving) != len(ids.split(",")):
            return None
        return op, group, sorted(moving), sorted(set(group) - moving), "XYZ".index(direction[1]), (
            1 if direction[0] == "+" else -1), distance

    def step(self, action):
        self.turn_feedback = None
        selection = self._selection(action)
        if selection is None:
            self.last_action = "invalid_group"
            return Transition(0)
        op, group, moving, other, axis, sign, distance = selection
        if op in ("turn", "counterturn"):
            self.last_action, self.turn_feedback = self._turn(moving, other, axis, sign, distance, op == "counterturn")
            return Transition(0)
        first, second = (moving, other) if sign == 1 else (other, moving)
        pairs = [(a, b, *(y - x for x, y in zip(self.origins[a], self.origins[b]))) for a in first for b in second]
        gap = int(self._command(f"gap {axis} {len(pairs)} " + " ".join(
            str(value) for pair in pairs for value in pair)))
        if op == "split":
            legal = gap == NO_BLOCKER
            if legal:
                self.groups.remove(group)
                self.groups.extend((sorted(moving), sorted(other)))
                self.groups.sort()
        else:
            amount = int(distance[0])
            legal = amount <= gap
            if legal:
                for piece in moving:
                    self.origins[piece][axis] += sign * amount
        self.last_action = "moved" if legal else "blocked"
        if legal:
            self.moves += 1
            self.picture = None
        return Transition(int(legal and op == "split"), self.success())

    def check_turn(self, action):
        selection = self._selection(action)
        if selection is None:
            return {"status": "invalid_group", "turn_feedback": None}
        op, _, moving, other, axis, sign, args = selection
        status, feedback = self._turn(moving, other, axis, sign, args, op == "counterturn", check=True)
        return {"status": status, "turn_feedback": feedback}

    def _turn(self, moving, other, axis, sign, args, inverse, *, check=False):
        u, v = map(int, args[:2])
        path = [tuple(map(float, s.split(","))) for s in args[2:]]
        if (u % 2 != v % 2 or
                any(abs(a) > 180 or abs(x) > 2 or abs(y) > 2 for a, x, y in path) or
                any(abs(p) > 2 * TURN_LIMIT for p in (u, v)) or
                any(abs(p) > TURN_LIMIT for i in moving + other for p in self.origins[i])):
            return "invalid_turn", None
        parts = [axis, int(sign < 0), int(inverse), u, v, len(path), *(x for p in path for x in p)]
        for group in (moving, other):
            parts.extend([len(group), *(x for i in group for x in (i, *self.origins[i]))])
        command = "check-turn" if check else "turn"
        result = json.loads(self._command(command + " " + " ".join(map(str, parts))))
        if isinstance(result, dict):
            return "blocked", result
        if check:
            return "clear", None
        for i, piece in zip(moving, result, strict=True):
            self.origins[i] = piece["origin"]
            self.voxels[i] = piece["voxels"]
        self.moves += 1
        self.picture = None
        return "moved", None

    def success(self):
        return len(self.groups) == len(self.voxels)

    def metrics(self):
        return {"fully_separated": self.success(), "moves": self.moves, "groups": deepcopy(self.groups),
                "separation_score": separation_score(self.groups, len(self.voxels))}

    def fingerprint(self):
        return state_hash(self.observe())

    def frame(self):
        if self.picture is None:
            parts = [str(len(self.groups))]
            for group in self.groups:
                parts.append(str(len(group)))
                for piece in group:
                    parts.extend(map(str, [piece, *self.origins[piece]]))
            if self._command("frame " + " ".join(parts)) != "ok":
                raise RuntimeError("BurrTools vector renderer failed")
            png = subprocess.check_output(["rsvg-convert", "-w", "800", "-h", "480", str(self.svg)])
            with Image.open(BytesIO(png)) as image:
                self.picture = np.array(image.convert("RGB"))
        return self.picture.copy()

    def close(self):
        if hasattr(self, "native"):
            self.native.stdin.close()
            try:
                self.native.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.native.kill()
                self.native.wait()
            finally:
                self.native.stdout.close()
        self.tmp.cleanup()
