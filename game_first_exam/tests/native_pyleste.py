"""Offline Pyleste conformance and grading tests. See tasks/pyleste/VALIDATION.md."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

import imageio.v2 as imageio
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "game_first_exam/runtime"),
                str(ROOT / "game_first_exam/benchmarks/pyleste"),
                os.environ.get("PYLESTE_DIR", "/srv/pyleste")]
import task_conventions as tc
from adapter import Adapter
from game_schemas import register_schemas
from grade import grade
from metric_rules import validate_metrics
from server import Game, InvalidAction
from PICO8 import PICO8
from Carts.Celeste import Celeste
import CelesteUtils as utils

register_schemas()
TASKS = {path.name: path for path in tc.iter_tasks() if path.parent.name == "pyleste"}


def load(task):
    instance = json.loads((task / "tests/instance.json").read_text())
    actions = json.loads((task / "solution/actions.json").read_text())
    return instance, actions


def state(pico):
    cart = pico.game
    objects = [(type(o).__name__, json.dumps(vars(o), default=vars, sort_keys=True))
               for o in cart.objects if o is not None]
    tiles = [pico.mget(cart.room.x * 16 + i % 16, cart.room.y * 16 + i // 16) for i in range(256)]
    return (cart.level_index(), cart.delay_restart, cart.freeze, cart.frames,
            cart.has_dashed, cart.has_key, cart.max_djump, tiles, objects,
            [pico.btn(bit) for bit in range(6)])


def direct(instance, masks):
    # Pyleste stores the current game in module globals, so record the full
    # independent trace before constructing the adapter's second cart.
    pico = PICO8(Celeste)
    level = instance["level_id"]
    if instance["custom_map"]:
        utils.replace_room(pico, level, instance["custom_map"])
    utils.load_room(pico, level)
    utils.skip_player_spawn(pico)
    trace = [state(pico)]
    for mask in masks:
        pico.set_inputs(*(bool(mask & (1 << bit)) for bit in range(6)))
        pico.step()
        trace.append(state(pico))
    return trace


def mask_for(alias):
    buttons = alias.split("_")
    return sum(1 << bit for bit, key in enumerate(("left", "right", "up", "down", "jump", "dash"))
               if key in buttons)


class NativePyleste(unittest.TestCase):
    def test_replays(self):
        self.assertEqual(len(TASKS), 4)
        for name, task in TASKS.items():
            instance, actions = load(task)
            masks = [mask_for(alias) for alias in actions]
            trace = direct(instance, masks)
            for inputs in (actions, list(map(str, masks))):
                game = Adapter(instance)
                self.assertEqual(game.fingerprint(), instance["initial_state_sha256"])
                self.assertEqual(trace[0], state(game.p8))
                for frame, action in enumerate(inputs, 1):
                    move = game.step(action)
                    self.assertEqual(trace[frame], state(game.p8), (name, frame))
                    level, delay, freeze = trace[frame][:3]
                    self.assertEqual(game.observe()["freeze"], freeze)
                    self.assertFalse(move.terminated or move.truncated)
                    self.assertEqual(move.policy_stop, bool(delay or level != instance["level_id"]))
                    self.assertEqual(move.reward, float(frame == len(inputs)))
                self.assertTrue(game.success())
                self.assertEqual(game.metrics()["exit_frames"], len(inputs))
            print(name, len(actions), "frames, aliases and masks match")

    def test_all_button_states(self):
        instance, _ = load(TASKS["pyleste-custom-tower-i01-standard"])
        labels = Adapter(instance).spec()["action_schema"]["enum"]
        self.assertEqual(set(label for label in labels if label.isdigit()), set(map(str, range(64))))
        self.assertEqual(len(labels), 64 + 15)
        masks = [int(label) if label.isdigit() else mask_for(label) for label in labels]
        trace = direct(instance, masks)
        game = Adapter(instance)
        for frame, (label, mask) in enumerate(zip(labels, masks), 1):
            was_frozen = game.observe()["freeze"] > 0
            game.step(label)
            self.assertEqual(trace[frame], state(game.p8), label)
            player = game.observe()["player"]
            if not was_frozen:
                self.assertEqual(player["p_dash"], bool(mask & 32))
                self.assertEqual(player["p_jump"], bool(mask & 16))
        before = game.fingerprint()
        for invalid in (-1, 63, True, "00", "+1", "64", "UP", "1.0", " 1"):
            with self.assertRaises(ValueError):
                game.step(invalid)
        self.assertEqual(before, game.fingerprint())

    def test_timing_and_read_only_observations(self):
        instance, actions = load(TASKS["pyleste-custom-spire-i01-standard"])
        game = Adapter(instance)
        seen = set()
        for action in actions:
            game.step(action)
            snapshot = game.observe()
            self.assertEqual(snapshot, game.observe())
            first = game.frame()
            self.assertIsNotNone(first)
            np.testing.assert_array_equal(first, game.frame())
            if snapshot["player"]:
                p = game.p8.game.get_player()
                for key in ("jbuffer", "p_dash", "dash_effect_time"):
                    self.assertEqual(snapshot["player"][key], getattr(p, key))
                self.assertEqual(snapshot["player"]["dash_accel_x"], p.dash_accel.x)
                self.assertEqual(snapshot["player"]["dash_accel_y"], p.dash_accel.y)
            for obj in snapshot["objects"]:
                if obj["type"] == "spring" and obj["delay"] > 0:
                    seen.add("spring")
                if obj["type"] == "balloon" and obj["timer"] > 0:
                    seen.add("balloon")
            if snapshot["freeze"] > 0:
                seen.add("freeze")
        self.assertEqual(seen, {"spring", "balloon", "freeze"})

    def test_same_room_spawn_is_not_a_clear(self):
        instance, _ = load(TASKS["pyleste-room-100m-i01-standard"])
        game = Adapter(instance)
        utils.load_room(game.p8, instance["level_id"])
        transition = game.step("0")
        self.assertFalse(transition.policy_stop or game.success())
        self.assertEqual(game.metrics()["final_level_id"], instance["level_id"])

    def test_public_budget_and_independent_grade(self):
        spire, actions = load(TASKS["pyleste-custom-spire-i01-standard"])
        room, _ = load(TASKS["pyleste-room-2100m-i01-standard"])
        cases = [(spire, ["0"] * spire["max_steps"], "step_limit", None),
                 (spire, ["0"] * (spire["max_steps"] - len(actions)) + actions, "policy_stop", "exited"),
                 (room, ["right"] * 12, "policy_stop", "dead"),
                 (room, ["0"], "agent_finished", None)]
        for task in TASKS.values():
            instance, sequence = load(task)
            cases.append((instance, sequence, "policy_stop", "exited"))
        for instance, sequence, reason, outcome in cases:
            with self.subTest(reason=reason, outcome=outcome), tempfile.TemporaryDirectory() as path:
                episode = Game(Adapter(instance), instance, path)
                with self.assertRaises(InvalidAction):
                    episode.submit({"action": "64", "expected_step": 0, "request_id": "bad"})
                for step, action in enumerate(sequence):
                    obs = episode.submit({"action": action, "expected_step": step, "request_id": str(step)})
                    self.assertEqual(obs["steps_remaining"], instance["max_steps"] - step - 1)
                episode.close()
                final = json.loads((Path(path) / "final.json").read_text())
                self.assertEqual(final["reason"], reason)
                events = [json.loads(line) for line in (Path(path) / "episode.jsonl").read_text().splitlines()]
                self.assertEqual([e["action"] for e in events if e["event"] == "step"], sequence)
                self.assertEqual(events[-1]["event"], "final")
                self.assertEqual(events[-1]["steps"], final["steps"])
                self.assertFalse(final["terminated"] or final["truncated"])
                self.assertEqual(final["metrics"]["outcome"], outcome)
                result = grade(final, instance, validate_metrics)
                print(instance["family"], final["steps"], reason, outcome, result["primary_score"])
                self.assertEqual(result["primary_score"], 100 if outcome == "exited" else 0)
                with imageio.get_reader(str(Path(path) / "replay.mp4")) as reader:
                    self.assertEqual(reader.count_frames(), len(sequence) + 1)
                bad_level = instance["level_id"] if outcome == "exited" else instance["level_id"] + 2
                for key, bad in (("final_level_id", bad_level), ("native_frames", -1),
                                 ("exit_frames", 0), ("delay_restart", 1)):
                    with self.assertRaises(ValueError):
                        grade(dict(final, metrics={**final["metrics"], key: bad}), instance, validate_metrics)


if __name__ == "__main__":
    unittest.main()
