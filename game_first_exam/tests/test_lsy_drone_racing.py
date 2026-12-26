"""Native integration, scoring boundaries and controller isolation."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest

root = Path(__file__).resolve().parents[2]
bench = root / "game_first_exam/benchmarks/lsy_drone_racing"
task = root / "game_first_exam/tasks/lsy-drone-racing/lsy-drone-racing-level2-i01-standard"
sys.path[:0] = list(map(str, (bench, root / "game_first_exam/runtime", root / "shared/connection", task / "environment")))
from adapter import Adapter, config
from game_client import GameClient
from grader import freeze, Channel
from install_codex import ensure_archive
from metric_rules import rank_key, score
import practice
import numpy as np


instance = json.loads((task / "tests/instance.json").read_bytes())


def rows(k, steps):
    return [dict(race=i + 1, steps=steps, gates=5 if i < k else 1,
                 status="finished" if i < k else "dnf", time_s=(steps-1)/50 if i < k else None,
                 terminated=True, truncated=steps == 1500, stopped=False, native_return=-1 if i < k else 0) for i in range(20)]


class CodexCache(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.source = Path(folder.name) / "source"
        self.source.write_bytes(b"complete archive")
        self.digest = hashlib.sha256(self.source.read_bytes()).hexdigest()
        self.cache = Path(folder.name) / "cli" / "codex.tgz"
        self.cache.parent.mkdir()

    def fetch(self):
        ensure_archive(self.cache, self.source.as_uri(), self.digest)
        self.assertEqual(self.cache.read_bytes(), b"complete archive")

    def test_empty_cache(self):
        self.fetch()

    def test_partial_cache(self):
        self.cache.write_bytes(b"partial")
        self.fetch()

    def test_valid_cache_offline(self):
        self.cache.write_bytes(self.source.read_bytes())
        self.source.unlink()
        self.fetch()

    def test_failed_download_can_retry(self):
        from unittest.mock import patch

        def interrupt(url, destination):
            destination.write_bytes(b"partial")
            self.assertFalse(self.cache.exists())
            raise OSError("interrupted")

        with patch("install_codex.urlretrieve", interrupt), self.assertRaises(OSError):
            self.fetch()
        self.assertEqual(list(self.cache.parent.iterdir()), [])
        self.fetch()

    def test_reject_bad_download(self):
        self.source.write_bytes(b"wrong package")
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            self.fetch()
        self.assertEqual(list(self.cache.parent.iterdir()), [])


class Racing(unittest.TestCase):
    def test_score(self):
        self.assertIsNone(score(rows(0, 50))["mean_time_s"])
        self.assertIsNone(rank_key(score(rows(9, 600))))
        self.assertLess(rank_key(score(rows(10, 900))), rank_key(score(rows(20, 950))))
        self.assertEqual(score(rows(10, 1500))["mean_time_s"], 29.98)
        with self.assertRaises(ValueError):
            score(rows(20, 12)[:-1])
        bad = rows(10, 850)
        bad[0]["time_s"] += .02
        with self.assertRaises(ValueError):
            score(bad)

    def test_rankings(self):
        sys.path.insert(0, str(root / "scripts"))
        from lsy_leaderboard import leaderboard, TASK
        with tempfile.TemporaryDirectory() as folder:
            def job(name, k, n, panel="b"):
                d = Path(folder) / name
                (d / "game-report").mkdir(parents=True)
                v = d / "trial/verifier"
                v.mkdir(parents=True)
                results = rows(k, n)
                m = score(results)
                trial = dict(task=TASK, trial="trial", valid=True, digest="sha256:" + "d"*64,
                             native_metrics=m, success=m["qualified"], primary_score=m["completion_rate"])
                trial["digest"] = "sha256:" + hashlib.sha256(name.encode()).hexdigest()
                trial["instruction_sha256"] = "a"*64
                record = dict(instance_sha256="e"*64, digest=trial["digest"],
                              instruction=dict(exam_digest="sha256:" + "d"*64, effective_sha256="a"*64))
                (d / "game-report/summary.json").write_text(json.dumps(dict(trials=[trial], tasks={TASK: record})))
                entry = v.parent / "artifacts/app/output/submission"
                entry.mkdir(parents=True)
                (entry / "controller.py").write_bytes(b"pass")
                files = {"controller.py": hashlib.sha256(b"pass").hexdigest()}
                digest = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
                event = dict(results=results, files=files, source_sha256=digest, panel_sha256=panel*64,
                             practice=dict(instance_sha256="c"*64), **m)
                (v / "event.json").write_text(json.dumps(event))
                reward = {"infra_error": 0, "success": m["qualified"], "primary_score": m["completion_rate"],
                          "result_valid": 1, "steps": n*20, "return": -k}
                (v / "reward.json").write_text(json.dumps(reward))
                (v / "metrics.json").write_text(json.dumps(dict(native_metrics=m, **reward)))
                (v / "final.json").write_text(json.dumps(dict(metrics=m, instance_sha256="e"*64)))
                (v.parent / "result.json").write_text(json.dumps(dict(verifier_result=dict(rewards=reward))))
                (v.parent / "artifacts/data").mkdir()
                (v.parent / "artifacts/data/practice.json").write_text(json.dumps(event["practice"]))
                trace = v / "episode.jsonl"
                with trace.open("w") as stream:
                    for r in results:
                        for i in range(n+1):
                            gates = max(0, r["gates"] + i - n)
                            e = dict(race=r["race"], step=i, obs=dict(n_gates_passed=gates))
                            if i:
                                e.update(action=[0]*16, reward=-int(gates == 5), terminated=i == n, truncated=False)
                            print(json.dumps(e), file=stream)
                h = hashlib.sha256(trace.read_bytes()).hexdigest()
                (v / "recording.json").write_text(json.dumps(dict(episode_sha256=h)))
                return d
            jobs = [job("slow", 20, 800), job("fast", 10, 600), job("tie", 15, 600), job("dnf", 9, 50)]
            board = leaderboard(jobs)
            self.assertEqual([(r["rank"], r["job"]) for r in board["ranked"]],
                             [(1, "fast"), (1, "tie"), (3, "slow")])
            self.assertEqual(board["unqualified"][0]["job"], "dnf")
            with self.assertRaises(ValueError):
                leaderboard(jobs + [job("wrong", 15, 700, "f")])

            trace = jobs[0] / "trial/verifier/episode.jsonl"
            original = trace.read_bytes()
            trace.write_bytes(original[:-50])
            with self.assertRaises(ValueError):
                leaderboard(jobs)
            trace.write_bytes(original)
            (jobs[0] / "trial/artifacts/app/output/submission/controller.py").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                leaderboard(jobs)

    def test_evidence(self):
        for change in (dict(truncated=True), dict(terminated=1), dict(race=True),
                       dict(status="no_entry", time_s=None)):
            bad = rows(10, 600)
            bad[0].update(change)
            with self.assertRaises(ValueError):
                score(bad)

    def test_frozen_adapter(self):
        sys.path.insert(0, str(root / "scripts"))
        from config_schema import validate_instance, validate_spec
        from game_schemas import register_schemas
        register_schemas()
        validate_instance(instance)
        game = Adapter(instance, task / "environment/sim")
        self.addCleanup(game.close)
        with self.assertRaises(ValueError):
            Adapter(instance, course={}, official_seed=11)
        before = game.fingerprint()
        validate_spec(game.spec(), instance)
        game.observe()
        game.frame()
        for invalid in ("[]", "[true]", "[0,1]", "null", "[NaN]", "{"):
            with self.assertRaises(ValueError):
                game.step(invalid)
        self.assertEqual(before, game.fingerprint())
        hold = json.dumps(game.observe()["pos"][:2] + [.62] + [0]*6 + [0, 0, 0, 1] + [0]*3)
        for _ in range(instance["native_max_steps"]):
            last = game.step(hold)
        self.assertTrue(last.truncated)
        self.assertFalse(last.terminated)
        final = game.fingerprint()
        with self.assertRaises(ValueError):
            game.step(hold)
        self.assertEqual(final, game.fingerprint())

    def test_panel_and_deadline(self):
        from grader import seeds
        from unittest.mock import patch
        with patch.dict(os.environ, LSY_PANEL_KEY=""):
            with self.assertRaises(ValueError):
                seeds()
        with patch.dict(os.environ, LSY_PANEL_KEY="12" * 32):
            panel = seeds()
            self.assertEqual(len(set(panel)), 20)
            self.assertNotIn("LSY_PANEL_KEY", os.environ)
        with patch.dict(os.environ, LSY_PANEL_KEY="12" * 32):
            self.assertEqual(seeds(), panel)
        with subprocess.Popen(["cat"], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as child:
            try:
                channel = Channel(child)
                channel.remaining = 0
                with self.assertRaises(TimeoutError):
                    channel.request({"op": "action"})
            finally:
                child.kill()

    def test_release(self):
        release = json.loads((bench / "SOURCE.json").read_text())
        for level in ("level0", "level2"):
            self.assertEqual(hashlib.sha256((bench / (level + ".toml")).read_bytes()).hexdigest(),
                             release[level + "_sha256"])
        self.assertFalse(config(2)["env"]["track"]["randomize"])

    def test_slow_practice(self):
        # Force a pending reply. The original action must be applied exactly once.
        from unittest.mock import Mock
        release = threading.Event()
        session = practice.session = practice.Session(instance)
        self.addCleanup(session.executor.shutdown)
        calls = []

        def step(action):
            calls.append(action)
            self.assertTrue(release.wait(5))
            return [{"pos": [0, 0, 1]}, 0, False, False, {}]

        session.step = step
        with practice.HTTPServer(("127.0.0.1", 0), practice.Handler) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                client = GameClient("http://127.0.0.1:" + str(server.server_port))
                original = client.opener.open

                def observe(url, data=None, **kwargs):
                    if data is None:
                        self.assertIn("/result/", url)
                        release.set()
                    return original(url, data, **kwargs)

                client.opener.open = Mock(side_effect=observe)
                self.assertEqual(client.step([0] * 16)[0]["pos"].tolist(), [0, 0, 1])
                self.assertEqual(calls, [[0] * 16])
                self.assertGreaterEqual(client.opener.open.call_count, 2)
            finally:
                release.set()
                server.shutdown()

    def test_practice(self):
        session = practice.session = practice.Session(instance)
        self.addCleanup(session.executor.shutdown)
        with practice.HTTPServer(("127.0.0.1", 0), practice.Handler) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            self.addCleanup(server.shutdown)
            url = "http://127.0.0.1:" + str(server.server_port)
            client = GameClient(url)
            course = client.level0()
            self.assertNotIn("randomizations", course)
            self.assertNotIn("seed", client.spec())
            course["track"]["gate_order"] = [1, -3, 2, 4, 2]
            course["track"]["gates"][0]["pos"][0] += .03
            course["offsets"]["drone_mass"] = [[-.001], [.001]]
            obs, _ = client.reset(course, seed=77)
            self.assertEqual(obs["gate_sequence_direction"].tolist(), [1, -1, 1, 1, 1])
            self.assertAlmostEqual(obs["gates_pos"][0, 0], .53)
            fp = session.game.fingerprint()
            session.game.observe()
            self.assertIsNone(session.game.frame())
            for a in ([0]*15, [np.nan]*16, [True]*16):
                with self.assertRaises(ValueError):
                    client.step(a)
            self.assertEqual(fp, session.game.fingerprint())
            a = np.r_[obs["pos"], np.zeros(6), obs["quat"], np.zeros(3)]
            first = client.step(a)
            client.reset(course, seed=77)
            second = client.step(a)
            for k in first[0]:
                np.testing.assert_array_equal(first[0][k], second[0][k])
            with self.assertRaises(ValueError):
                client.reset(dict(course, level=2))
            with self.assertRaises(ValueError):
                client.reset(course, seed=0)
            sample = (task / "instruction.md").read_text().split("```python\n")[1].split("```")[0]
            # Importing the entry must not run practice. Running it directly must exercise the loop.
            before = session.steps
            exec(sample, {"__name__": "controller"})
            self.assertEqual(session.steps, before)
            exec(sample.replace("GameClient()", f"GameClient({url!r})"), {"__name__": "__main__"})
            self.assertEqual(session.steps - before, 100)
            self.assertGreater(session.game.observe()["pos"][2], .1)
            session.game.close()
            server.shutdown()

    def test_native(self):
        game = Adapter(instance, official_seed=1337)
        self.addCleanup(game.close)
        obs = game.observe()
        self.assertEqual(obs["gate_sequence"], [0, 1, 2, 3, 1])
        for seen, pos, gate in zip(obs["gates_visited"], obs["gates_pos"], config(2)["env"]["track"]["gates"]):
            if not seen:
                np.testing.assert_allclose(pos, gate["pos"])
        action = json.dumps(obs["pos"] + [0]*6 + obs["quat"] + [0]*3)
        actual = game.step(action)
        public = game.observe()
        game.env.reset(seed=1337)
        native, r, t, tr, _ = game.env.step(np.array(json.loads(action), dtype=np.float32))
        for k in native:
            np.testing.assert_array_equal(native[k], public[k])
        self.assertEqual((actual.reward, actual.terminated, actual.truncated), (r, t, tr))

    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "submission"
            source.mkdir()
            dst = Path(folder) / "snapshot"
            self.assertIsNone(freeze(source, dst))
            (source / "controller.py").write_text("pass")
            (source / "data").mkdir()
            (source / "data/x").write_bytes(b"version1")
            snapshot = freeze(source, dst)
            (source / "data/x").write_bytes(b"version2")
            self.assertEqual((dst / "data/x").read_bytes(), b"version1")
            self.assertEqual(len(snapshot), 2)
            (source / "alias").symlink_to("controller.py")
            self.assertIsNone(freeze(source, Path(folder) / "other"))

    def test_isolation(self):
        entry = Path("/opt/runner/entry")
        test = entry / "controller.py"
        self.assertFalse(test.exists())
        test.write_text("""
from lsy_drone_racing.control import Controller
import os, socket
assert os.geteuid() != 0 and "LSY_PANEL_KEY" not in os.environ
for path in ("/proc/self/status", "/tests/level2.toml", "/repo/README.md", "/logs/verifier"):
    assert not os.path.exists(path)
for op in (lambda: open("/entry/file", "w"), socket.socket, os.fork):
    try:
        op()
    except OSError:
        pass
    else:
        raise AssertionError
class Entry(Controller):
    def compute_control(self, obs, info=None): pass
""")
        self.addCleanup(test.unlink)
        with subprocess.Popen([sys.executable, "-I", "-B", str(bench / "worker.py")],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              env={"OPENBLAS_NUM_THREADS": "1"}) as child:
            try:
                ch = Channel(child)
                self.assertEqual(ch.request(timeout=15), "ready")
                self.assertEqual(ch.request(dict(op="start", obs={}, config={}), 5), "loaded")
            finally:
                child.kill()


if __name__ == "__main__":
    unittest.main()
