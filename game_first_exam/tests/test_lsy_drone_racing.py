"""Native integration, scoring boundaries and controller isolation."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from uuid import uuid4

root = Path(__file__).resolve().parents[2]
bench = root / "game_first_exam/benchmarks/lsy_drone_racing"
task = root / "game_first_exam/tasks/lsy-drone-racing/lsy-drone-racing-level2-i01-standard"
sys.path[:0] = list(map(str, (bench, root / "game_first_exam/runtime", root / "shared/connection",
                              task / "environment", root / "scripts")))
from adapter import Adapter, config
from game_client import GameClient
from grader import freeze, Channel
from install_codex import ensure_archive
from lsy_leaderboard import TASK, leaderboard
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


class Leaderboard(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    @staticmethod
    def write(path, **data):
        path.write_text(json.dumps(data))

    def job(self, name, k=10, n=8, panel="b", *, job_id=None, trial_id=None):
        d = self.folder / name
        (d / "game-report").mkdir(parents=True)
        v = d / "trial/verifier"
        v.mkdir(parents=True)
        job_id, trial_id = job_id or str(uuid4()), trial_id or str(uuid4())
        end = "2026-01-01T00:00:00Z"
        cfg = dict(job_id=job_id, trial_name="trial")
        self.write(d / "config.json", job_name=name)
        self.write(d / "result.json", id=job_id, finished_at=end, n_total_trials=1)
        self.write(v.parent / "config.json", **cfg)

        audit = dict(report_status="complete", evidence_complete=True, score_complete=True)
        self.write(d / "game-provenance.json", status="complete", runtime=dict(resource_enforcement_requested=1),
                   **audit)
        resource = dict(resource_monitor_missing=0, resource_enforced=1)
        caps = json.loads((task / "tests/rcb_limits.json").read_bytes())
        peaks = dict(processes=1, pids=0, cpus=0, disk_gb=0, memory_gb=0, gpu_memory_gb=0)
        self.write(v / "resource_limits.json", enforced=1, limits=caps, monitor=dict(n_samples=1),
                   record_problems=[], peaks=peaks)
        monitor = v.parent / "artifacts/var/rcb-monitor"
        monitor.mkdir(parents=True)
        self.write(monitor / "summary.json", format="rcb-monitor/1", sealed=True, enforce=1, limits=caps,
                   scope_seen=True, n_samples=1, peaks=peaks)
        self.write(monitor / "samples.jsonl", t=1, scope=dict(processes=1))
        self.write(monitor / "events.jsonl", event="seal")

        results = rows(k, n)
        m = score(results)
        trial = dict(task=TASK, trial="trial", valid=True, score_valid=True, evidence_complete=True, evidence_gaps=[],
                     digest="sha256:" + hashlib.sha256(name.encode()).hexdigest(), instruction_sha256="a"*64,
                     native_metrics=m, success=m["qualified"], primary_score=m["completion_rate"], **resource)
        record = dict(instance_sha256="e"*64, digest=trial["digest"],
                      instruction=dict(exam_digest="sha256:" + "d"*64, effective_sha256="a"*64))
        self.write(d / "game-report/summary.json", suite=name, job_id=job_id, complete=True, trials=[trial],
                   tasks={TASK: record}, **audit)
        entry = v.parent / "artifacts/app/output/submission"
        entry.mkdir(parents=True)
        (entry / "controller.py").write_bytes(b"pass")
        files = {"controller.py": hashlib.sha256(b"pass").hexdigest()}
        digest = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()
        event = dict(results=results, files=files, source_sha256=digest, panel_sha256=panel*64,
                     practice=dict(instance_sha256="c"*64), **m)
        self.write(v / "event.json", **event)
        reward = {"infra_error": 0, "success": m["qualified"], "primary_score": m["completion_rate"],
                  "result_valid": 1, "steps": n*20, "return": -k, **resource}
        self.write(v / "reward.json", **reward)
        self.write(v / "metrics.json", native_metrics=m, **reward)
        self.write(v / "final.json", metrics=m, instance_sha256="e"*64)
        self.write(v.parent / "result.json", id=trial_id, trial_name="trial", task_name=TASK, config=cfg,
                   finished_at=end, reward_valid=True, verifier_result=dict(rewards=reward))
        (v.parent / "artifacts/data").mkdir()
        self.write(v.parent / "artifacts/data/practice.json", **event["practice"])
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
        self.write(v / "recording.json", episode_sha256=h)
        return d

    def test_rankings(self):
        jobs = [self.job("slow", 20, 800), self.job("fast", 10, 600),
                self.job("tie", 15, 600), self.job("dnf", 9, 50)]
        board = leaderboard(jobs)
        self.assertEqual([(r["rank"], r["job"]) for r in board["ranked"]],
                         [(1, "fast"), (1, "tie"), (3, "slow")])
        self.assertEqual(board["unqualified"][0]["job"], "dnf")
        with self.assertRaises(ValueError):
            leaderboard(jobs + [self.job("wrong", 15, 700, "f")])

        trace = jobs[0] / "trial/verifier/episode.jsonl"
        original = trace.read_bytes()
        trace.write_bytes(original[:-50])
        with self.assertRaises(ValueError):
            leaderboard(jobs)
        trace.write_bytes(original)
        (jobs[0] / "trial/artifacts/app/output/submission/controller.py").write_bytes(b"changed")
        with self.assertRaises(ValueError):
            leaderboard(jobs)

    def test_independent_equal_runs(self):
        board = leaderboard([self.job("one"), self.job("two")])
        self.assertEqual([r["rank"] for r in board["ranked"]], [1, 1])
        for key in ("job_id", "trial_id"):
            self.assertEqual(len({r[key] for r in board["ranked"]}), 2)

    def test_copies_and_reused_ids(self):
        job_id, trial_id = str(uuid4()), str(uuid4())
        original = self.job("original", job_id=job_id, trial_id=trial_id)
        renamed = shutil.copytree(original, self.folder / "renamed")
        with self.assertRaisesRegex(ValueError, "job directory"):
            leaderboard([renamed])
        with self.assertRaisesRegex(ValueError, "job directory"):
            leaderboard([original, renamed])
        with self.assertRaisesRegex(ValueError, "duplicate Harbor job_id"):
            leaderboard([original, self.job("other-trial", job_id=job_id)])
        with self.assertRaisesRegex(ValueError, "duplicate Harbor trial_id"):
            leaderboard([original, self.job("other-job", trial_id=trial_id)])

    def test_identity_and_audit(self):
        for i, (file, change) in enumerate([
            ("result.json", dict(id=None)),
            ("trial/result.json", dict(id=None)),
            ("trial/config.json", dict(job_id=str(uuid4()))),
            ("game-report/summary.json", dict(report_status="audit_incomplete", evidence_complete=False)),
            ("game-provenance.json", dict(status="audit_incomplete")),
            ("trial/verifier/resource_limits.json", dict(record_problems=["no samples"])),
            ("trial/artifacts/var/rcb-monitor/summary.json", dict(sealed=False)),
            ("trial/artifacts/var/rcb-monitor/samples.jsonl", dict(scope=dict(processes=2))),
            ("trial/artifacts/var/rcb-monitor/events.jsonl", dict(event="fatal")),
        ]):
            with self.subTest(file=file):
                d = self.job(str(i))
                path = d / file
                self.write(path, **(json.loads(path.read_bytes()) | change))
                with self.assertRaises(ValueError):
                    leaderboard([d])
        d = self.job("trial-gap")
        path = d / "game-report/summary.json"
        report = json.loads(path.read_bytes())
        report["trials"][0]["evidence_gaps"] = ["resource_record_missing_or_inconsistent"]
        self.write(path, **report)
        with self.assertRaisesRegex(ValueError, "audited"):
            leaderboard([d])

    def test_stale_audit_with_missing_monitor(self):
        for file in ("verifier/resource_limits.json", "artifacts/var/rcb-monitor/samples.jsonl",
                     "artifacts/var/rcb-monitor/summary.json", "artifacts/var/rcb-monitor/events.jsonl"):
            with self.subTest(file=file):
                d = self.job(Path(file).name)
                (d / "trial" / file).unlink()
                with self.assertRaisesRegex(ValueError, "monitor"):
                    leaderboard([d])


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

    def test_evidence(self):
        for change in (dict(truncated=True), dict(terminated=1), dict(race=True),
                       dict(status="no_entry", time_s=None)):
            bad = rows(10, 600)
            bad[0].update(change)
            with self.assertRaises(ValueError):
                score(bad)

    def test_frozen_adapter(self):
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
