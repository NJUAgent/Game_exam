"""Real engine, public client, policy sandbox, collection and live-grade tests."""

import base64
import gzip
import hashlib
import io
import json
import os
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "game_first_exam/benchmarks/driftline"
sys.path[:0] = [
    str(B),
    str(ROOT / "game_first_exam/runtime"),
    str(ROOT / "shared/connection"),
    str(ROOT / "scripts"),
]
from adapter import Adapter, digest
from config_schema import validate_instance, validate_spec
from driftline_leaderboard import check_monitor, leaderboard, totals
from game_client import GameClient
from game_schemas import load_schema
from grade import grade
from instance_schema import frozen
from metric_rules import ZERO, validate_metrics, verify
from native_screen import Screen, ScreenError
from practice import Handler, HTTPServer, Session
from program import run, validate
from race import official, save
from replay import export

load_schema("driftline")


def controls(name):
    path = (
        ROOT
        / "game_first_exam/tasks/driftline"
        / f"driftline-{name}-i01-standard/solution/actions.json"
    )
    return json.loads(path.read_text())


def program(actions):
    return {"manifest.json": {"version": 1, "mode": "actions"}, "actions.json": actions}


class SoftwareTestScreen(Screen):
    """Run the same browser payload on CPU-only CI workers, outside the simulator."""

    browser_args = (
        "--enable-unsafe-swiftshader",
        "--use-angle=swiftshader",
        "--disable-dev-shm-usage",
    )

    @staticmethod
    def _check_renderer(attrs):
        renderer = attrs["auxAttributes"]["glRenderer"]
        if "SwiftShader" not in renderer:
            raise AssertionError(renderer)
        return renderer


class DriftlineTests(unittest.TestCase):
    def setUp(self):
        if os.environ.get("DRIFTLINE_TEST_RENDERER") == "swiftshader":
            self.enterContext(patch("adapter.Screen", SoftwareTestScreen))

    def test_production_requires_accelerated_nvidia(self):
        for name, status in (("SwiftShader", "enabled"), ("NVIDIA", "disabled")):
            with self.assertRaises(ScreenError):
                Screen._check_renderer(
                    {
                        "auxAttributes": {"glRenderer": name},
                        "featureStatus": {"webgl": status},
                    }
                )

    def game(self, track="crossover"):
        instance = validate_instance(frozen(track))
        g = Adapter(instance)
        self.addCleanup(g.close)
        self.assertEqual(g.fingerprint(), instance["initial_state_sha256"])
        validate_spec(g.spec(), instance)
        return g

    def test_native_golden(self):
        for name, splits, ticks in [
            ("crossover", [12410, 23550, 34540, 41140], 5329),
            ("showcase", [5800, 16540, 24160, 33800, 44810, 52610, 71130], 8225),
        ]:
            g = self.game(name)
            h = g.fingerprint()
            first = g.observe()
            self.assertEqual(first, g.observe())
            with Image.open(io.BytesIO(base64.b64decode(first["image"]))) as png:
                self.assertEqual(png.tobytes(), g.image().tobytes())
            self.assertEqual(g.screen.captures, 1)
            self.assertIsNone(g.frame())
            # Exercise native DOM overlays as well as the WebGL canvas.
            screen = g.screen

            def hud(screen=screen):
                return screen.page.locator("body").inner_text()

            text = screen.worker.submit(hud).result()
            for label in ("LAP 1/1", "KM/H", "CP 0/", "RECORDS", "GOLD", "AUTHOR"):
                self.assertIn(label, text)
            self.assertEqual(h, g.fingerprint())
            acts = controls(name)
            best = []
            for i in range(0, len(acts), 400):
                g.advance(
                    acts[i : i + 400],
                    lambda game, a, log=best: log.append(game.progress.best),
                )
            self.assertEqual(sorted(best), best)
            self.assertEqual(g.observe()["tick"], ticks)
            self.assertEqual(g.screen.captures, 2)
            self.assertEqual(g.splits, splits)
            self.assertEqual(g.row["ms"], ticks * 10)
            self.assertEqual(g.ticks, ticks)
            self.assertEqual(g.metrics()["rank_time_ms"], ticks * 10)
            self.assertEqual(g.metrics()["progress"], 1.0)
            self.assertTrue(g.success())
            with self.assertRaises(ValueError):
                g.step(json.dumps(ZERO))

    def test_manual_and_automatic_recovery(self):
        g = self.game("showcase")
        g.advance([[1, 0, 0, False, False]] * 648)
        self.assertEqual((g.ticks, g.respawns, len(g.splits)), (648, 1, 0))
        high = g.progress.best
        self.assertGreater(high, 0)
        self.assertLess(high, 112124)
        g.advance([[0, 0, 0, False, True]] * 10)
        self.assertEqual((g.ticks, g.respawns, g.progress.best), (658, 11, high))
        h = self.game("showcase")
        h.advance(controls("showcase")[:580])
        self.assertEqual(len(h.splits), 1)
        h.advance([[0, 0, 0, False, True]] * 4)
        self.assertEqual(h.progress.best, 112124)

    def test_off_grid_frames_and_screen_fault(self):
        bundle = {
            "manifest.json": {"version": 1, "mode": "driver"},
            "driver.js": """
                function wantsFrame(t){return t === 1 || t === 3}
                function act(o){
                  if(o.tick === 5)throw 1;
                  return [0,0,0,false,false]
                }""",
        }
        game = self.game()
        frames = []

        def capture():
            frames.append(game.ticks)
            return Image.new("RGB", (960, 540))

        with patch.object(game, "image", side_effect=capture):
            run(game, bundle)
        self.assertEqual(frames, [0, 1, 3])
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch("adapter.Screen", side_effect=OSError),
        ):
            final, grade_result = self.race(Path(tmp), bundle)
        self.assertEqual(final["error"]["phase"], "native_screen")
        self.assertEqual(grade_result["infra_error"], 1)
        self.assertIsNone(grade_result["primary_score"])

    def test_sandbox(self):
        game = self.game()
        source = """function act(o,p,actions){
          if(Object.keys(o).sort().join()!=='height,rgb,tick,width' ||
             typeof process!=='undefined' || typeof require!=='undefined' ||
             o.rgb.length!==960*540*3 || o.tick>=p.limit)throw 0;
          return actions[0]
        }"""
        bundle = {
            "manifest.json": {"version": 1, "mode": "driver"},
            "driver.js": source,
            "actions.json": [[1, 0, 0, False, False]],
            "params.json": {"limit": 23},
        }
        run(game, bundle)
        self.assertEqual((game.ticks, game.status), (23, "policy_error"))
        self.assertGreater(game.progress.best, 0)
        self.assertGreater(game.metrics()["progress"], 0)
        self.assertEqual(game.metrics()["rank_time_ms"], 180000)
        # This test uses three independent drivers. Release each browser before
        # opening the next one, as the single-session practice service does.
        game.close()
        for source in [
            "function act(){while(true){}}",
            "function act(){return [1,0,2,false,false]}",
        ]:
            g = self.game()
            run(g, {**bundle, "driver.js": source})
            self.assertEqual((g.status, g.ticks), ("policy_error", 0))
            g.close()

    def race(self, folder, bundle):
        inst = validate_instance(frozen("crossover"))
        snapshot = {"task": digest(inst), "version": 1, "bundle": bundle}
        with patch("replay.export"):
            final = official(inst, folder, snapshot)
        verify(folder, final, inst)
        return final, grade(final, inst, validate_metrics)

    def test_driver_startup_and_policy_error(self):
        bundle = {
            "manifest.json": {"mode": "driver", "version": 1},
            "driver.js": "function act(){return [0,0,0,false,false]}",
        }
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with patch("program.ROOT", folder):
                final, result = self.race(folder, bundle)
            self.assertEqual(final["error"]["phase"], "driver_startup")
            self.assertEqual(
                (
                    result["infra_error"],
                    result["environment_error"],
                    final["invalid_actions"],
                ),
                (1, 1, 0),
            )
            self.assertFalse(result["result_valid"])
            self.assertIsNone(result["primary_score"])
        for source in ("throw 1", "function act(){throw 1}"):
            with self.subTest(source=source), tempfile.TemporaryDirectory() as tmp:
                final, result = self.race(Path(tmp), {**bundle, "driver.js": source})
                self.assertTrue(result["result_valid"])
                self.assertEqual(
                    (
                        result["infra_error"],
                        result["primary_score"],
                        final["invalid_actions"],
                    ),
                    (0, 0, 1),
                )
                self.assertEqual(final["metrics"]["end_reason"], "policy_error")

    def test_recorded_actions(self):
        bundle = {
            "manifest.json": {"mode": "driver", "version": 1},
            "driver.js": "function act(o){if(o.tick)throw 1; return [1,0,0,false,false]}",
        }
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            final, _ = self.race(folder, bundle)
            self.assertEqual(final["steps"], 1)
            trace = folder / "race.jsonl.gz"
            first, last = [
                json.loads(line)
                for line in gzip.decompress(trace.read_bytes()).splitlines()
            ]
            self.assertIsNone(first[1])
            adjusted = last[3] + 1
            forged = dict(final, metrics=dict(final["metrics"], best_mm=adjusted))
            self.check_trace(
                folder, forged, [first, [*last[:3], adjusted]], invalid=True
            )
            for index, value in [
                (0, ZERO),
                (1, {"bad": 1}),
                (1, None),
                (1, [0, 0, 2, False, False]),
                (1, [0, 0, 0, 0, 0]),
                (1, ZERO),
            ]:
                with self.subTest(index=index, value=value):
                    frames = [first.copy(), last.copy()]
                    frames[index][1] = value
                    self.check_trace(folder, final, frames, invalid=True)
            # Same physical frame, but a sealed sequence is directly comparable.
            snapshot = json.loads((folder / "sealed.json").read_text())
            snapshot["bundle"] = program([last[1]])
            save(folder / "sealed.json", snapshot)
            final["submission_sha256"] = digest(snapshot)
            del final["driver_actions_sha256"]
            padding = [
                2,
                ZERO,
                dict(last[2], state=dict(last[2]["state"], tick=302)),
                last[3],
            ]
            final["steps"] = 2
            self.check_trace(folder, final, [first, last, padding])
            for frame in ([1, ZERO, *last[2:]], [2, last[1], *padding[2:]]):
                frames = [first, last, padding]
                frames[frame[0]] = frame
                self.check_trace(folder, final, frames, invalid=True)

    def check_trace(self, folder, final, frames, invalid=False):
        raw = gzip.compress(b"".join(json.dumps(f).encode() + b"\n" for f in frames))
        (folder / "race.jsonl.gz").write_bytes(raw)
        evidence = dict(final, trajectory_sha256=hashlib.sha256(raw).hexdigest())
        if invalid:
            with self.assertRaises(ValueError):
                verify(folder, evidence)
        else:
            verify(folder, evidence)

    def test_watchdog(self):
        class Lap:
            status = "running"
            ticks = 0

            def advance(self, batch, sink):
                self.ticks += len(batch)
                self.ended = time.monotonic()
                self.status = "finished"

        for start in (119.999, 120, 120.001, 119):
            with (
                self.subTest(start=start),
                patch("program.time.monotonic", side_effect=[0, start, 121]),
            ):
                lap = Lap()
                if start > 120:
                    with self.assertRaises(TimeoutError):
                        run(lap, program([ZERO] * 250))
                    self.assertEqual(lap.ticks, 0)
                else:
                    run(lap, program([ZERO] * 250))
                    self.assertEqual(
                        (lap.status, lap.ticks, lap.ended), ("finished", 250, 121)
                    )
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch("race.run", side_effect=TimeoutError),
        ):
            final, result = self.race(Path(tmp), program([ZERO]))
            self.assertEqual(final["error"]["phase"], "simulation_watchdog")
            self.assertFalse(result["result_valid"])
            self.assertIsNone(result["primary_score"])

    def test_monitor_required_per_trial(self):
        with tempfile.TemporaryDirectory() as tmp:
            trial = Path(tmp) / "driftline-showcase-i01-standard__short"
            path = trial / "artifacts/var/rcb-monitor/summary.json"
            path.parent.mkdir(parents=True)
            rewards = {"resource_monitor_missing": 0, "resource_limit_exceeded": 0}
            summary = {"sealed": True, "scope_seen": True, "n_samples": 1}
            with self.assertRaisesRegex(ValueError, trial.name):
                check_monitor(trial, rewards)
            for bad in ({"sealed": False}, {"scope_seen": False}, {"n_samples": 0}):
                save(path, {**summary, **bad})
                with self.assertRaisesRegex(ValueError, trial.name):
                    check_monitor(trial, rewards)
            save(path, summary)
            for key in rewards:
                with self.assertRaisesRegex(ValueError, trial.name):
                    check_monitor(trial, {**rewards, key: 1})
            check_monitor(trial, rewards)

    def test_boundaries(self):
        for v in [
            [0, 0, float("nan"), False, False],
            [0, 1, 0, 0, 0],
            [1, 0, 0, False, False, 2],
            [1.1, 0, 0, False, False],
        ]:
            with self.assertRaises(ValueError):
                validate(program([v]))
        with self.assertRaises(ValueError):
            validate(program([ZERO] * 18001))
        for extra in [
            {"seed": 1},
            {"development_s": 1200},
            {"observation_profile": "full"},
            {"reset": True},
        ]:
            with self.assertRaises(ValueError):
                validate_instance({**frozen("crossover"), **extra})
        g = self.game()
        sequence = controls("crossover")
        run(g, program([ZERO] * (18000 - len(sequence)) + sequence))
        self.assertEqual(
            (g.ticks, g.status, g.metrics()["progress"]), (18000, "finished", 1.0)
        )
        self.assertEqual(g.metrics()["rank_time_ms"], 180000)
        idle = self.game()
        run(idle, program([ZERO]))
        self.assertEqual(
            (idle.ticks, idle.status, idle.metrics()["progress"]),
            (18000, "timeout", 0),
        )

        self.assertEqual(idle.metrics()["rank_time_ms"], 180000)

    def test_gallery_accepts_graded_agent_timeout(self):
        from driftline_gallery import groups

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            t = root / "job/driftline-showcase-i01-standard__test"
            data = t / "artifacts/data"
            data.mkdir(parents=True)
            (t / "verifier").mkdir()
            save(data / "road.json", {})
            save(
                data / "final.json",
                {
                    "benchmark": "driftline",
                    "metrics": {},
                    "instance_sha256": "a" * 64,
                    "submission_sha256": "b" * 64,
                    "trajectory_sha256": "c" * 64,
                },
            )
            save(
                t / "verifier/metrics.json",
                {
                    "result_valid": True,
                    "infra_error": 0,
                    "native_metrics": {},
                },
            )
            for reason, accepted in [
                ("AgentTimeoutError", True),
                ("VerifierTimeoutError", False),
            ]:
                save(
                    t / "result.json",
                    {
                        "agent_info": {
                            "name": "test",
                            "model_info": {"name": "test-model"},
                        },
                        "exception_info": {"exception_type": reason},
                        "started_at": "2026-01-01",
                        "task_checksum": "d" * 64,
                    },
                )
                self.assertEqual(bool(groups(root)), accepted)

    def test_suite_ranking(self):
        def row(model, elapsed, mm, agent="agent"):
            def track(best, ms):
                return {
                    "best_mm": best,
                    "length_mm": 1000000,
                    "progress": best / 1000000,
                    "rank_time_ms": ms,
                    "end_reason": "finished" if best == 1000000 else "timeout",
                }

            tracks = {
                "crossover": track(1000000, elapsed),
                "showcase": track(mm, 180000),
            }
            return dict(agent=agent, model=model, **totals(tracks))

        slower = row("slow", 70000, 300000)
        faster = row("fast", 60000, 300000)
        more = row("further", 98000, 300001)
        tie = row("tie", 98000, 300001)
        control = row(None, 10000, 1000000, "oracle")
        self.assertEqual(faster["completion_fraction"], "13/20")
        self.assertEqual(faster["overall_completion"], 0.65)
        self.assertEqual(faster["total_time_ms"], 240000)
        two_finishes = row("complete", 180000, 1000000)
        self.assertEqual(
            leaderboard([faster, two_finishes])["ranking"][0]["model"], "complete"
        )
        # Same arithmetic mean, different distribution across the two tracks.
        split = totals(
            {
                k: {
                    **v,
                    "best_mm": 650000,
                    "progress": 0.65,
                    "end_reason": "timeout",
                    "rank_time_ms": 180000,
                }
                for k, v in faster["tracks"].items()
            }
        )
        self.assertEqual(split["completion_fraction"], faster["completion_fraction"])
        self.assertEqual(
            leaderboard([dict(model="split", agent="agent", **split), faster])[
                "ranking"
            ][0]["model"],
            "fast",
        )
        board = leaderboard([slower, faster, control, more, tie])
        self.assertEqual(board["controls"], [control])
        self.assertEqual(
            [(r["rank"], r["model"]) for r in board["ranking"]],
            [(1, "further"), (1, "tie"), (3, "fast"), (4, "slow")],
        )
        with self.assertRaises(ValueError):
            leaderboard([faster, faster])
        with self.assertRaises(ValueError):
            totals({"crossover": faster["tracks"]["crossover"]})

    def test_client_and_seal(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            inst = frozen("crossover")
            session = Session(inst, out)
            self.addCleanup(session.close)
            save(out / "start.json", {"utc": time.time()})
            server = HTTPServer(("127.0.0.1", 0), Handler)
            server.session = session
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
            c = GameClient("http://127.0.0.1:" + str(server.server_port))
            spec = c.spec()
            self.assertEqual(
                Image.open(io.BytesIO(base64.b64decode(spec["outline"]))).size,
                (720, 540),
            )
            first = c.reset()
            self.assertEqual(first, c.observe())
            self.assertEqual(set(first), {"tick", "image", "done", "finished"})
            self.assertEqual(
                Image.open(io.BytesIO(base64.b64decode(first["image"]))).size,
                (960, 540),
            )
            self.assertNotEqual(c.step([ZERO], 0)["image"], first["image"])
            with self.assertRaises(ValueError):
                c.step([ZERO], 0)
            self.assertEqual(c.observe()["tick"], 1)
            sub = out / "candidate"
            sub.mkdir()
            for key, value in program(controls("crossover")).items():
                save(sub / key, value)
            receipt = c.submit(sub)
            save(sub / "actions.json", [[1]])
            with self.assertRaises(ValueError):
                c.submit(sub)
            self.assertTrue(c.finalize(receipt)["sealed"])
            with self.assertRaises(ValueError):
                c.reset()
            audit = [
                json.loads(line) for line in (out / "practice.jsonl").read_text().splitlines()
            ]
            self.assertEqual(audit[0]["op"], "spec")
            self.assertEqual(audit[0]["frames"], 0)
            steps = [r for r in audit if r["op"] == "step"]
            self.assertEqual([r["accepted"] for r in steps], [True, False])
            self.assertEqual([r["frames"] for r in steps], [2, 2])
            self.assertTrue(steps[0]["renderer"])
            self.assertEqual(audit[-1]["op"], "reset")
            self.assertFalse(audit[-1]["accepted"])
            self.assertFalse(any("image" in r or "actions" in r for r in audit))
            save(out / "end.json", {"ended": time.time()})
            with patch("replay.video", return_value=1):
                final = session.finish()
            verify(out, final, inst)
            self.assertEqual(final["submission_sha256"], receipt["sha256"])
            self.assertEqual(grade(final, inst, validate_metrics)["success"], 1)
            for field, value in [
                ("rank_time_ms", 0),
                ("rank_time_ms", 53290.0),
                ("progress", 0.99),
            ]:
                bad = dict(final, metrics={**final["metrics"], field: value})
                with self.assertRaises(ValueError):
                    grade(bad, inst, validate_metrics)
            with self.assertRaises(FileExistsError):
                session.finish()
            data = out / "race.jsonl.gz"
            data.write_bytes(data.read_bytes()[:-1])
            with self.assertRaises(ValueError):
                verify(out, final, inst)
            with self.assertRaises(ValueError):
                export([out], out, ["invalid"])

    def test_development_budget(self):
        for family in ("crossover", "showcase"):
            with self.subTest(family=family), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                session = Session(frozen(family), root)
                save(root / "start.json", {"utc": 1000})
                with patch("practice.time.time", return_value=1000) as clock:
                    self.assertEqual(session.remaining(), 1800)
                    clock.return_value = 2200
                    self.assertEqual(session.remaining(), 600)
                    session.handle("submit", program([ZERO]))
                    clock.return_value = 2799.5
                    receipt = session.handle("submit", program([ZERO, ZERO]))
                    self.assertEqual(receipt["version"], 2)
                    clock.return_value = 2800
                    self.assertEqual(session.remaining(), 0)
                    with self.assertRaises(ValueError):
                        session.handle("submit", program([ZERO]))
                    self.assertEqual(session.receipt, receipt)

    def test_cutoff(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            session = Session(frozen("crossover"), root)
            save(
                root / "start.json",
                {"utc": time.time() - session.instance["development_s"] - 1},
            )
            with self.assertRaises(ValueError):
                session.handle("submit", program([ZERO]))
            save(root / "end.json", {})
            final = session.finish()
            self.assertEqual(final["metrics"]["end_reason"], "no_submission")
            self.assertEqual(final["metrics"]["rank_time_ms"], 180000)
            for fake in [{"best_mm": 1, "progress": 1 / 837886}, {"rank_time_ms": 0}]:
                with self.assertRaises(ValueError):
                    grade(
                        dict(final, metrics={**final["metrics"], **fake}),
                        session.instance,
                        validate_metrics,
                    )
            self.assertEqual(
                grade(final, session.instance, validate_metrics)["primary_score"], 0
            )
            self.assertFalse((root / "replay.mp4").exists())


if __name__ == "__main__":
    unittest.main()
