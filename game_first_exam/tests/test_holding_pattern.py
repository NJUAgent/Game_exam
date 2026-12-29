"""Pinned Node/WASM/native equivalence, single-submission lifecycle and isolated scoring."""
import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zlib

ROOT = Path(__file__).resolve().parents[1]
BENCHMARK = ROOT / "benchmarks/holding-pattern"
sys.path[:0] = [str(BENCHMARK), str(ROOT / "runtime")]

import instance_schema
from adapter import Adapter
from config_schema import register_instance_schema
from grade import grade
from metric_rules import validate_metrics
from server import Game, InvalidAction

register_instance_schema(instance_schema)
NATIVE = Path(os.environ.get("HOLDING_PATTERN_NATIVE", "/srv/native"))
if Path("/srv/node_modules").is_dir():
    os.environ.setdefault("NODE_PATH", "/srv/node_modules")


class HoldingPatternTests(unittest.TestCase):
    def test_fixed_penalties_do_not_double_count_progress(self):
        result = dict(handled=13, flights=13, errors=0, collisions=1, delayPts=0, fuelPts=0)
        score = instance_schema.dispatch_score
        self.assertAlmostEqual(score("native_result", result, 1400), 100 * 13 / 15)
        self.assertAlmostEqual(score("native_result", dict(result, delayPts=2800), 1400), 50 * 13 / 15)
        for family, (_, _, arrivals, departures, _) in instance_schema.ASSIGNMENTS.items():
            total = arrivals + departures
            limit = instance_schema.PENALTY_LIMITS[family]
            for n in range(total + 1):
                partial = dict(result, collisions=0, handled=n, flights=total, delayPts=limit,
                               score=limit + 2000 * (total - n))
                self.assertAlmostEqual(score("native_result", partial, limit), 100 * n / total)
        game, _ = self.open_game()
        with self.assertRaisesRegex(ValueError, "penalty target"):
            instance_schema.validate(dict(game.instance, penalty_limit=1))

    def open_game(self, family="mixed-traffic"):
        task = ROOT / "tasks/holding-pattern" / f"holding-pattern-{family}-i01-standard"
        instance = json.loads((task / "tests/instance.json").read_text())
        record = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, HOLDING_PATTERN_NATIVE=str(NATIVE),
                                     HOLDING_PATTERN_REPLAY=str(record / "replay.html")))
        game = Game.open(Adapter, instance, task / "environment/sim", record)
        self.addCleanup(game.close)
        self.assertIsNone(game.final)
        return game, (task / "solution/MyTower.js").read_text()

    @staticmethod
    def submit(game, source, request_id="tower"):
        action = base64.b64encode(zlib.compress(source.encode())).decode()
        return game.submit({"action": action, "expected_step": 0, "request_id": request_id})

    @staticmethod
    def native(assignment, code):
        direct = """
        const fs = require('node:fs'), [native, id] = process.argv.slice(1);
        const engine = require(native + '/js/sim.js')();
        const level = require(native + '/js/levels.js').levels.find(x => x.id === id);
        const sim = engine.createSim(level, fs.readFileSync(0, 'utf8'));
        while (!sim.finished) sim.step(100);
        console.log(JSON.stringify(sim.result()));
        """
        result = subprocess.run(["node", "-e", direct, str(NATIVE), assignment], input=code,
                                capture_output=True, text=True, check=True, timeout=5)
        return json.loads(result.stdout)

    def test_oracles_match_native_and_replay_the_same_result(self):
        for family in instance_schema.ASSIGNMENTS:
            with self.subTest(family=family):
                game, source = self.open_game(family)
                first_hash = game.adapter.fingerprint()
                before = game.observe()
                self.assertEqual(before["observation"], game.observe()["observation"])
                self.assertEqual(first_hash, game.adapter.fingerprint())
                self.assertEqual(game.spec()["reset_budget"], 0)
                reply = self.submit(game, source)
                self.assertEqual(self.submit(game, source), reply)  # Lost-reply recovery is not another episode.
                with self.assertRaisesRegex(ValueError, "episode closed"):
                    self.submit(game, source, request_id="second-program")
                self.assertTrue(reply["done"])
                native = self.native(game.instance["assignment"], source)
                self.assertEqual(native, reply["observation"]["result"])
                self.assertEqual(game.final["reason"], "native_terminated")
                self.assertEqual(grade(game.final, game.instance, validate_metrics)["primary_score"], 100)
                replay = (game.output / "replay.html").read_text()
                data = replay.split("const {name, frames, verdict} = ", 1)[1].split(";\n", 1)[0]
                replay_data = json.loads(data)
                self.assertEqual(replay_data["frames"][0]["time"], 0)
                self.assertEqual(replay_data["frames"][-1]["result"], native)
                self.assertNotIn(source.strip(), replay)
                # Load both embedded scripts against the real radar with a stub canvas.
                smoke = """
                const fs = require('node:fs'), vm = require('node:vm');
                const ctx = new Proxy({}, {get: () => () => {}});
                const nodes = {radar: {getContext: () => ctx, getBoundingClientRect: () => ({width: 800})},
                               title: {}, seek: {value: '0'}, play: {}, clock: {}, score: {}};
                const page = vm.createContext({window: {}, document: {getElementById: id => nodes[id]}});
                const html = fs.readFileSync(0, 'utf8');
                for (const script of html.matchAll(/<script>\\s*([\\s\\S]*?)<\\/script>/g)) vm.runInContext(script[1], page);
                nodes.seek.value = nodes.seek.max;
                nodes.seek.oninput();
                if (!nodes.score.textContent.includes('Native penalty:')) process.exit(1);
                """
                subprocess.run(["node", "-e", smoke], input=replay, text=True, check=True, timeout=5)
                print(f"{family}: native penalty={native['score']}, handled={native['handled']}, "
                      f"collisions={native['collisions']}", flush=True)
                game.final["metrics"]["native_result"]["collisionPts"] += 1000
                with self.assertRaisesRegex(ValueError, "inconsistent native"):
                    grade(game.final, game.instance, validate_metrics)

    def test_partial_credit_and_forged_score(self):
        game, _ = self.open_game()
        self.submit(game, 'class MyTower extends Tower { onDepartureReady(p) { p.clearForTakeoff(); } }')
        result = game.final['metrics']['native_result']
        self.assertTrue(0 < result['handled'] < result['flights'])
        verdict = grade(game.final, game.instance, validate_metrics)
        self.assertEqual(verdict['success'], 0)
        self.assertTrue(0 < verdict['primary_score'] < 100)
        game.final['metrics']['dispatch_score'] = 100
        with self.assertRaisesRegex(ValueError, 'dispatch score'):
            grade(game.final, game.instance, validate_metrics)

    def test_early_close_and_invalid_source_are_valid_zeroes(self):
        game, _ = self.open_game()
        with self.assertRaises(InvalidAction):
            game.submit({"action": "$", "expected_step": 0, "request_id": "invalid-envelope"})
        self.assertEqual(game.steps, 0)
        game.finalize("agent_finished")
        self.assertEqual(grade(game.final, game.instance, validate_metrics)["success"], 0)

        for source in ("A" * 32769, "class MyTower extends"):
            game, _ = self.open_game()
            self.submit(game, source)
            self.assertEqual(game.final["reason"], "step_limit")
            self.assertEqual(game.final["metrics"]["controller_status"],
                             "invalid_source" if len(source) > 32768 else "invalid_controller")
            self.assertEqual(grade(game.final, game.instance, validate_metrics)["success"], 0)

    def test_isolated_noop_and_native_overtime(self):
        game, _ = self.open_game()
        code = """class MyTower extends Tower {
          onTick(world) {
            if (typeof process !== 'undefined' || typeof fetch !== 'undefined' ||
                typeof require !== 'undefined' || typeof setTimeout !== 'undefined') throw Error('host access');
            for (const p of world.planes) if (world.find(p.id) !== p) throw Error('identity');
          }
        }"""
        reply = self.submit(game, code)
        self.assertTrue(reply["done"])
        self.assertEqual(game.final["reason"], "native_truncated")
        self.assertEqual(game.final["metrics"]["native_result"]["errors"], 0)
        self.assertEqual(grade(game.final, game.instance, validate_metrics)["success"], 0)

    def test_nonreturning_controller_is_scored_zero_not_as_infrastructure(self):
        game, _ = self.open_game()
        self.submit(game, "class MyTower extends Tower { onTick() { while (true) {} } }")
        self.assertEqual(game.final["metrics"]["controller_status"], "controller_timeout")
        self.assertTrue(grade(game.final, game.instance, validate_metrics)["result_valid"])
        self.assertEqual(grade(game.final, game.instance, validate_metrics)["success"], 0)


if __name__ == "__main__":
    unittest.main()
