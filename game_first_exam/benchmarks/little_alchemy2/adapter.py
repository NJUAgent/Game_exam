"""Load only the researchers' pinned local Game rules, without model calls."""
import ast
from collections import defaultdict
from copy import deepcopy
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import re

from config_schema import ADAPTER_VERSION, validate_instance
from contracts import Transition
from encoding import state_hash
from instance_schema import CAPABILITIES, points

ACTION_PATTERN = r"[^+\r\n]+\+[^+\r\n]+"
RULES = {"__init__", "check_goals", "check_combination"}


def load_game(assets, hashes):
    files = {}
    for name, expected in hashes.items():
        data = (Path(assets) / name).read_bytes()
        # The Git source may be checked out with CRLF. Published data are checked byte-for-byte.
        if name.endswith(".py"):
            data = data.replace(b"\r\n", b"\n")
        if sha256(data).hexdigest() != expected:
            raise ValueError(f"Little Alchemy 2 asset digest mismatch: {name}")
        files[name] = data

    tree = json.loads(files["alchemy2Gametree.json"])
    names = {int(code): value["name"] for code, value in tree.items()}
    table = defaultdict(list)
    csv_text = files["alchemy2CombinationTable.csv"].decode("utf-8")
    for row in csv.DictReader(io.StringIO(csv_text)):
        left, right, success, result = map(int, (row["first"], row["second"], row["success"], row["result"]))
        for pair in ((left, right), (right, left)):
            table[pair].append((success, result))

    source = ast.parse(files["gpt_gameprocess.py"], filename="gpt_gameprocess.py")
    native = next(node for node in source.body if isinstance(node, ast.ClassDef) and node.name == "Game")
    native.body = [method for method in native.body if isinstance(method, ast.FunctionDef) and method.name in RULES]
    if {method.name for method in native.body} != RULES:
        raise ValueError("pinned experiment is missing native game rules")
    namespace = {"element_code_to_name": names, "combination_table": dict(table), "print": lambda *_: None}
    # The hash above pins the trusted experiment, and only its three local rule methods run.
    exec(compile(ast.Module(body=[native], type_ignores=[]), "gpt_gameprocess.py", "exec"), namespace)
    return namespace["Game"]("base")


class Adapter:
    def __init__(self, instance, assets=None):
        validate_instance(instance)
        if assets is None:
            raise ValueError("expected the trusted experiment asset directory")
        self._game = load_game(assets, instance["release"]["asset_sha256"])
        self._initial_size = len(self._game.inventory)
        self._attempts = 0
        self._limit = instance["max_steps"]
        self._last = None
        self._closed = False
        self._targets = dict(instance["targets"])

    def spec(self):
        return {
            "adapter_version": ADAPTER_VERSION, "capabilities": dict(CAPABILITIES),
            "action_schema": {"type": "string", "pattern": ACTION_PATTERN, "max_length": 256},
            "actions": "Combine two inventory elements by name, separated by +.",
            "observation": "Settled inventory, attempt count, feedback and next decision unlocks.",
            "targets": dict(self._targets),
        }

    def observe(self):
        return {"inventory": sorted(self._game.inventory), "attempts": self._attempts, "last": deepcopy(self._last)}

    def step(self, action):
        if self._closed:
            raise ValueError("Little Alchemy 2 episode closed")
        if not isinstance(action, str) or len(action) > 256 or not re.fullmatch(ACTION_PATTERN, action):
            raise ValueError("expected two element names separated by +")
        a, b = (token.strip().lower() for token in action.split("+"))
        before = set(self._game.inventory)
        # The research loop unlocks just before a new decision. A read, a
        # rejected request or collection must never create an additional turn.
        self._game.check_goals()
        if a in self._game.inventory and b in self._game.inventory:
            success, result, message = self._game.check_combination(a, b)
        else:
            success, result, message = 0, None, "Both elements must be in the inventory."
        added = sorted(self._game.inventory - before)
        self._attempts += 1
        self._last = {"pair": [a, b], "match": bool(success), "result": result, "message": message, "added": added}
        # Report the same ingredient choices as the upstream next decision,
        # without crediting a milestone until that decision really happens.
        next_unlocks = []
        if self._attempts < self._limit and not (self._targets and self.success()):
            preview = deepcopy(self._game)
            preview.check_goals()
            next_unlocks = sorted(preview.inventory - self._game.inventory)
        self._last["next_unlocks"] = next_unlocks
        if self._targets:
            reward = sum(self._targets.get(name, 0) for name in added)
            return Transition(float(reward), terminated=self.success())
        return Transition(float(len(added)))

    def success(self):
        if self._targets:
            return self._targets.keys() <= self._game.inventory
        return len(self._game.inventory) - self._initial_size >= 80

    def metrics(self):
        inventory = self._game.inventory
        discoveries = len(inventory) - self._initial_size
        achieved = sorted(self._targets.keys() & inventory)
        return {"discoveries": discoveries, "inventory_size": len(inventory), "attempts": self._attempts,
                "inventory": sorted(inventory), "achieved": achieved,
                "points": points(discoveries, achieved, self._targets)}

    def fingerprint(self):
        return state_hash(self.observe())

    def frame(self):
        from scoreboard import scoreboard
        return scoreboard("little_alchemy2", self)

    def close(self):
        self._closed = True
