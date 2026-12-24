"""Native six-car regression tests. No network or paid model calls."""

import base64
import json
import socket
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from pathlib import Path

G = Path(__file__).resolve().parents[1]
B = G / "benchmarks/qqspeed"
sys.path[:0] = [str(B), str(G / "runtime")]
from adapter import Adapter, action, digest
from config_schema import validate_spec
from instance_schema import frozen, validate
from metric_rules import metrics, verify, hardware
from practice import Session, disconnected
from program import Driver, validate as check_bundle
from race import official


def bundle(keys):
    return {"manifest.json": {"version": 1, "mode": "actions"}, "actions.json": keys}


class SixCars(unittest.TestCase):
    def test_software_renderer_rejected(self):
        self.assertFalse(hardware("ANGLE (Google, Vulkan, SwiftShader)"))
        self.assertFalse(hardware(None))
        self.assertFalse(hardware("NVIDIA OpenGL"))
        self.assertTrue(hardware("ANGLE (NVIDIA, Vulkan 1.4.312, NVIDIA)"))

    def test_fast_sequence(self):
        for family in ("city", "egypt"):
            with self.subTest(family=family), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                (root / "start.json").write_text(json.dumps(dict(utc=time.time())))
                s = Session(frozen(family), root)
                task = G / "tasks/qqspeed" / f"qqspeed-{family}-i01-standard"
                keys = json.loads((task / "solution/actions.json").read_text())
                try:
                    receipt = s.handle("submit", bundle([1]))
                    runs = (
                        [0],
                        [0] * 181 + [1] * 18000,
                        keys,
                        [1] * 215 + [128, 1, 128, 5] + [1] * 1200,
                    )
                    for sequence in runs:
                        fast = s.handle("run", bundle(sequence))
                        self.assertTrue(fast["done"])
                        self.assertIsNone(fast["png"])
                        self.assertEqual(s.practice.views, 0)
                        self.assertEqual(s.receipt, receipt)
                        with self.assertRaises(ValueError):
                            s.handle("observe", None)
                        s.handle("reset", None)
                        g = s.practice
                        while g.status == "running":
                            batch = sequence[g.ticks : g.ticks + 512]
                            g.advance(batch or [0] * 512)
                        self.assertEqual(g.observe(), {k: fast[k] for k in g.observe()})
                    self.assertEqual(g.image().size, (960, 540))
                    self.assertEqual(g.views, 1)
                    self.assertTrue(hardware(g.renderer))
                    with self.assertRaises(ValueError):
                        s.handle("run", bundle([True]))
                    self.assertEqual(s.receipt, receipt)
                finally:
                    s.close()

    def test_oracle_and_evidence(self):
        for m, ticks in [("city", 5249), ("egypt", 5373)]:
            inst = frozen(m)
            task = G / "tasks/qqspeed" / f"qqspeed-{m}-i01-standard"
            keys = json.loads((task / "solution/actions.json").read_text())
            sealed = dict(task=digest(inst), version=1, bundle=bundle(keys))
            with tempfile.TemporaryDirectory() as d:
                root = Path(d)
                result = official(inst, root, sealed)
                self.assertEqual(result["metrics"]["race_ticks"], ticks)
                self.assertEqual(result["metrics"]["place"], 1)
                self.assertTrue(result["success"])
                verify(root, result, inst)
                with self.assertRaises(ValueError):
                    verify(root, {**result, "practice_renderer": "SwiftShader"}, inst)
                self.assertIn("seekRace", (root / "demo.html").read_text())
                with self.assertRaises(FileExistsError):
                    official(inst, root, sealed)
                with self.assertRaises(ValueError):
                    verify(
                        root,
                        {**result, "metrics": dict(result["metrics"], place=5)},
                        inst,
                    )
                with self.assertRaises(ValueError):
                    verify(root, {**result, "metrics": dict(result["metrics"], race_score=100)}, inst)
                (root / "race.jsonl.gz").write_bytes(b"tampered")
                with self.assertRaises(ValueError):
                    verify(root, result, inst)

    def test_cancelled_practice(self):
        server, peer = socket.socketpair()
        with tempfile.TemporaryDirectory() as folder, server, peer:
            root = Path(folder)
            (root / "start.json").write_text(json.dumps(dict(utc=time.time())))
            s = Session(frozen("city"), root)
            try:
                receipt = s.handle("submit", bundle([1]))
                checks = []

                def cancel():
                    checks.append(True)
                    if len(checks) == 2:
                        peer.close()
                    return disconnected(server)

                self.assertFalse(disconnected(server))
                result = s.handle("run", bundle([1] * 18181), cancelled=cancel)
                self.assertEqual(result["tick"], 2048)
                self.assertEqual(s.receipt, receipt)
                self.assertTrue(s.handle("run", bundle([1] * 18181))["done"])
                self.assertEqual(s.handle("submit", bundle([0]))["version"], 2)
            finally:
                s.close()

    def test_session(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            clock = root / "start.json"
            clock.write_text(json.dumps(dict(utc=time.time())))
            s = Session(frozen("city"), root)
            try:
                spec = s.handle("spec", None)
                validate_spec(
                    {
                        k: v
                        for k, v in spec.items()
                        if k in ("action_schema", "adapter_version", "capabilities")
                    },
                    s.instance,
                )
                self.assertTrue(base64.b64decode(spec["outline"]).startswith(b"\x89PNG"))
                init = s.practice.fingerprint()
                s.handle("reset", None)
                self.assertEqual(s.practice.fingerprint(), init)
                with self.assertRaises(ValueError):
                    s.handle("step", [spec["episode"], 0, [1]])
                with self.assertRaises(ValueError):
                    s.handle("step", [s.episode, 0, [0, 256]])
                self.assertEqual(s.practice.ticks, 0)
                s.handle("step", [s.episode, 0, [128] * 182 + [0, 128, 128, 0, 128]])
                g = s.practice
                self.assertEqual(g.resets, 2)
                self.assertEqual(g.ticks, 187)
                state = g.fingerprint()
                o = s.handle("observe", None)
                self.assertEqual(set(o), {"episode", "tick", "status", "done", "png"})
                self.assertEqual(o, s.handle("observe", None))
                self.assertEqual(state, g.fingerprint())
                self.assertEqual(g.image().size, (960, 540))
                self.assertEqual(len(g.row[35]), 5)
                driver = Driver(
                    {
                        "driver.js": 'function act(o){return !o.rgb?"view":o.rgb.length===480*270*3?[1,128]:-1}'
                    }
                )
                try:
                    self.assertEqual(driver.next(g), [1, 128])
                finally:
                    driver.close()
                r = s.handle("submit", bundle([0]))
                with self.assertRaises(ValueError):
                    s.handle("submit", bundle([256]))
                self.assertEqual(s.receipt, r)
                s.handle("finalize", r)
                with self.assertRaises(ValueError):
                    s.handle("reset", None)
            finally:
                s.close()

    def test_native_ai_grace(self):
        g = Adapter(frozen("city"))
        try:
            g.advance([0] * 181)
            while g.status == "running":
                g.advance([1] * 512)
            self.assertEqual(g.status, "grace_expired")
            self.assertEqual(g.metrics()["place"], 6)
            self.assertEqual(g.metrics()["progress"], 0.867808)
            self.assertEqual(g.ticks, 6448)
            with self.assertRaises(ValueError):
                g.advance([1])
        finally:
            g.close()

    def test_driver_channels(self):
        # Includes 0 and 255, which must survive the QuickJS string boundary.
        driver = Driver(
            {
                "driver.js": """
            function act(o) {
              if (!o.rgb) return "view";
              if (o.rgb.length !== 480*270*3) return -1;
              for (let i=0; i<256; i++) {
                if (o.rgb.charCodeAt(i) !== i+1) return -1;
              }
              return 1;
            }
        """
            }
        )
        try:
            self.assertEqual(driver.exchange(b"0\n"), b'"view"\n')
            n = 480 * 270 * 3
            rgb = (bytes(range(256)) * (n // 256 + 1))[:n]
            self.assertEqual(driver.exchange(b"image\n" + rgb), b"1\n")
        finally:
            driver.close()

    def test_capture_matches_compositor(self):
        from io import BytesIO
        from PIL import Image

        for family in ("city", "egypt"):
            g = Adapter(frozen(family))
            try:
                # Freeze presentation timing only for two screenshots of one frame.
                g.page.add_style_tag(
                    content=("* {animation-play-state: paused !important; transition: none !important;}")
                )
                g.page.evaluate("document.fonts.ready")
                for keys in ([0] * 181, [1] * 240):
                    g.advance(keys)
                    before = g.fingerprint()
                    actual = g.image()
                    reference = Image.open(BytesIO(g.page.screenshot())).convert("RGB")
                    self.assertEqual(actual.size, (960, 540))
                    self.assertTrue(actual.tobytes() == reference.tobytes())
                    self.assertEqual(before, g.fingerprint())
            finally:
                g.close()

    def test_deadline(self):
        import tomllib

        for family in ("city", "egypt"):
            task = G / "tasks/qqspeed" / f"qqspeed-{family}-i01-standard"
            config = tomllib.loads((task / "task.toml").read_text())
            instance = frozen(family)
            self.assertEqual(instance["development_s"], 1800)
            self.assertEqual(config["agent"]["timeout_sec"], instance["development_s"])
            for path in ("tests/instance.json", "environment/sim/instance.json"):
                self.assertEqual(json.loads((task / path).read_text()), instance)
            with self.subTest(family=family), tempfile.TemporaryDirectory() as d:
                root = Path(d)
                (root / "start.json").write_text(json.dumps(dict(utc=1000)))
                s = Session(instance, root)
                with patch("practice.time.time", return_value=2201):
                    self.assertEqual(s.remaining(), 599)
                    s.handle("submit", bundle([0]))
                with patch("practice.time.time", return_value=2799.99):
                    receipt = s.handle("submit", bundle([1]))
                with patch("practice.time.time", return_value=2800):
                    self.assertEqual(s.remaining(), 0)
                    for op in ("reset", "submit", "step", "run", "observe"):
                        with self.assertRaises(ValueError):
                            s.handle(op, bundle([0]))
                    self.assertEqual(s.receipt, receipt)

    def test_validation(self):
        for v in [-1, True, 1.0, 256]:
            self.assertRaises(ValueError, action, v)
        for v in [[], [0] * 18182, [False]]:
            self.assertRaises(ValueError, check_bundle, bundle(v))
        for v in [dict(seed=3), dict(development_s=999), dict(family="other")]:
            self.assertRaises(ValueError, validate, dict(frozen("city"), **v))

    def test_single_leaderboard(self):
        sys.path.insert(0, str(G.parent / "scripts"))
        from rank_qqspeed import rank

        def row(name, place, ticks, progress):
            def course(t):
                return dict(
                    place=place,
                    race_ticks=t or 18000,
                    finished=t is not None,
                    progress=1 if t else progress,
                )

            return dict(label=name, courses={"city": course(ticks), "egypt": course(None)})

        results = rank(
            [
                row("a", 1, 5001, 0.99),
                row("b", 6, 5000, 0.2),
                row("c", 1, 5000, 0.2),
                row("d", 1, None, 0.99),
                row("e", 1, 5000, 0.1),
            ]
        )
        self.assertEqual(
            [(r["label"], r["rank"]) for r in results],
            [("b", 1), ("c", 1), ("e", 3), ("a", 4), ("d", 5)],
        )
        with self.assertRaises(ValueError):
            rank([row("a", 1, 5000, 0.99), dict(label="b", courses={"city": {}})])

    def test_early_runtime_failure(self):
        from program import PolicyError, SandboxStartupError

        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp)
            with patch("program.ROOT", missing), self.assertRaises(SandboxStartupError):
                Driver({"driver.js": "function act(){return 0}"})
            (missing / "sandbox.py").write_text("print('wrong handshake', flush=True)")
            with patch("program.ROOT", missing), self.assertRaises(SandboxStartupError):
                Driver({"driver.js": "function act(){return 0}"})
        with (
            patch("program.subprocess.Popen", side_effect=OSError("spawn")),
            self.assertRaises(SandboxStartupError),
        ):
            Driver({"driver.js": "function act(){return 0}"})
        with self.assertRaises(PolicyError):
            Driver({"driver.js": "throw Error('entrant init')"})

    def test_official_fault_attribution(self):
        import instance_schema
        from config_schema import register_instance_schema
        from grade import grade
        from metric_rules import validate_metrics
        from contextlib import nullcontext

        register_instance_schema(instance_schema)
        instance = frozen("city")
        good = "function act(){return Array(250).fill(1)}"
        for label, source, valid in (
            ("normal", good, True),
            ("entrant_init", "throw Error('entrant')", True),
            ("entrant_callback", "function act(){throw Error('entrant')}", True),
            ("missing_runtime", good, False),
        ):
            with self.subTest(label=label), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                driver = {"manifest.json": {"version": 1, "mode": "driver"}, "driver.js": source}
                sealed = dict(task=digest(instance), version=1, bundle=driver)
                with patch("program.ROOT", root) if not valid else nullcontext():
                    final = official(instance, root, sealed)
                verify(root, final, instance)
                result = grade(final, instance, validate_metrics)
                self.assertEqual(result["result_valid"], valid)
                self.assertEqual(result["infra_error"], int(not valid))
                if not valid:
                    self.assertEqual(final["reason"], "environment_error")
                    self.assertEqual(final["error"]["stage"], "sandbox_startup")
                    self.assertEqual((final["steps"], final["invalid_actions"]), (0, 0))
                    self.assertIsNone(result["primary_score"])
                    self.assertIsNone(final["metrics"])
                    with self.assertRaises(ValueError):
                        verify(root, dict(final, result_valid=True), instance)
                elif label.startswith("entrant"):
                    self.assertEqual(final["metrics"]["end_reason"], "policy_error")
                    self.assertEqual(final["invalid_actions"], 1)
                    self.assertEqual(result["primary_score"], 0)
                else:
                    self.assertGreater(final["steps"], 0)
                    self.assertEqual(final["invalid_actions"], 0)
                    self.assertEqual(final["metrics"]["end_reason"], "grace_expired")

    def test_terminal_priority(self):
        from metric_rules import validate_metrics

        inst = frozen("city")
        for ticks, finished, grace, first, expected in (
            (18181, True, True, 290, "finished"),
            (18181, True, False, 300, "finished"),
            (18181, False, True, 290, "grace_expired"),
            (18181, False, False, 291, "timeout"),
            (18181, False, False, -1, "timeout"),
            (18180, False, True, 289.95, "grace_expired"),
        ):
            with self.subTest(expected=expected, grace=grace, first=first):
                g = Adapter.__new__(Adapter)
                g.instance, g.ticks, g.row = inst, ticks, [0] * 39
                g.row[12], g.row[29] = finished, (ticks - 181) / 60
                g.row[36], g.row[37], g.row[38] = list(range(6)), first, grace
                g._terminal()
                self.assertEqual(g.status, expected)
                m = metrics(g.status, ticks, g.row, 100, [], 0)
                final = dict(success=finished, terminated=finished, steps=ticks, metrics=m,
                             invalid_actions=0, submission_sha256="sealed")
                final["return"] = 0.0
                validate_metrics(final, inst)
                for bad in {"finished", "timeout", "grace_expired", "policy_error"} - {expected}:
                    with self.assertRaises(ValueError):
                        validate_metrics(dict(final, metrics=dict(m, end_reason=bad)), inst)
                if not finished:
                    with self.assertRaises(ValueError):
                        validate_metrics(dict(final, metrics=dict(m, first_finish_s=291 if grace else 290)), inst)

    def test_last_tick_evidence(self):
        """Run the trace verifier on synthetic six-car races up to the final input."""
        import gzip
        import hashlib

        inst = frozen("city")
        road = dict(map="city", length=100, html=inst["html_sha256"])
        limit = inst["max_steps"]
        renderer = "ANGLE (NVIDIA, Vulkan)"
        timing = dict(renderer=renderer, views=0, render_s=0, driver_s=0, advance_s=0)

        def frame(i, first_finish, finished, grace):
            row = [0] * 39
            row[29] = max(0, i - 181) / 60
            row[35] = [[0] * 18 for _ in range(5)]
            row[36], row[37] = list(range(6)), -1
            if row[29] >= first_finish:
                row[35][0][7:9] = [1, first_finish]
                row[37] = first_finish
            if i == limit:
                row[12], row[38] = finished, grace
                if finished:
                    row[36] = [0, 3, 1, 2, 4, 5]
            return row

        for finished, first, flag, expected in (
            (True, 290, False, "finished"),
            (False, 290, True, "grace_expired"),
            (False, 291, False, "timeout"),
            (False, 290, False, "grace_expired"),  # clock and native flag disagree
        ):
            with self.subTest(expected=expected, flag=flag), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                trace = root / "race.jsonl.gz"
                (root / "road.json").write_text(json.dumps(road))
                with gzip.open(trace, "wt", compresslevel=1) as stream:
                    for i in range(limit + 1):
                        row = frame(i, first, finished, flag)
                        if i == 0:
                            inst["initial_state_sha256"] = digest([road, 0, row])
                        stream.write(json.dumps([i, 0 if i else None, row]) + "\n")
                seal = dict(task=digest(inst), version=1, bundle=bundle([0]))
                (root / "sealed.json").write_text(json.dumps(seal))
                final = dict(
                    success=finished, terminated=finished, steps=limit, invalid_actions=0,
                    submission_sha256=digest(seal), road_sha256=digest(road),
                    trajectory_sha256=hashlib.sha256(trace.read_bytes()).hexdigest(),
                    timing=timing, practice_renderer=renderer,
                    metrics=metrics(expected, limit, row, road["length"], [], 0),
                )
                final["return"] = 0.0
                if expected == "grace_expired" and not flag:
                    with self.assertRaisesRegex(ValueError, "terminal evidence mismatch"):
                        verify(root, final, inst)
                else:
                    verify(root, final, inst)

    def test_watchdog_boundary(self):
        from types import SimpleNamespace
        from program import run

        for start in (899.999, 900.0, 900.001):
            for completes in (False, True):
                with self.subTest(start=start, completes=completes):
                    g = SimpleNamespace(ticks=0, status="running", failure=None)
                    now = [0.0]

                    def advance(actions, sink):
                        g.ticks += len(actions)
                        now[0] = 901.0
                        if completes:
                            g.status = "finished"

                    def stop():
                        if g.ticks == 0:
                            now[0] = start
                        return False

                    g.advance = advance
                    with patch("program.time.monotonic", side_effect=lambda: now[0]):
                        run(g, bundle([1]), stop=stop)
                    self.assertEqual(g.ticks, int(start <= 900))
                    if completes and start <= 900:
                        self.assertEqual((g.status, g.failure), ("finished", None))
                    else:
                        self.assertEqual((g.status, g.failure), ("policy_error", "wall_timeout"))

        # The image/decision stage can carry a driver over the deadline before admission.
        g = SimpleNamespace(ticks=0, status="running", driver_s=0, render_s=0, failure=None)
        driver = {"manifest.json": {"version": 1, "mode": "driver"}, "driver.js": "function act(){return 1}"}
        with patch("program.Driver") as cls, patch("program.time.monotonic", side_effect=[0,899,899,901,901]):
            cls.return_value.next.return_value = [1]
            run(g, driver)
            self.assertEqual((g.ticks, g.status, g.failure), (0, "policy_error", "wall_timeout"))

    def test_image_prerequisites(self):
        for path in [G / "tests/envs/qqspeed.Dockerfile",
                     *(G / "tasks/qqspeed").glob("*/environment/sim/Dockerfile")]:
            text = path.read_text()
            self.assertLess(text.index("libatomic1"), text.index("python -m playwright install"))
            self.assertIn(frozen("city")["html_sha256"], text)

    def test_order(self):
        row = [0] * 39
        row[37] = -1

        def score(place, n, done):
            row[36] = [0, 1, 2, 4, 5]
            row[36].insert(place - 1, 3)
            row[11] = 199
            return metrics("finished" if done else "timeout", n + 181, row, 100, [], 0)["race_score"]

        self.assertLess(score(1, 18000, True), score(6, 1000, True))
        self.assertEqual(score(1, 5400, True), score(6, 5400, True))
        self.assertEqual(score(6, 5400, True), 97)
        self.assertEqual(score(1, 18000, True), 90)
        self.assertEqual(score(1, 18000, False), score(6, 18000, False))
        self.assertEqual(score(1, 18000, False), 39.8)
        self.assertGreater(score(3, 4000, True), score(3, 4001, True))
        self.assertGreater(score(6, 18000, True), score(6, 18000, False))


if __name__ == "__main__":
    if "--cpu-contracts" in sys.argv:
        # Hosted Linux runners lack NVIDIA devices. The native target runs every
        # test on the GPU host and fails if Chromium falls back to software.
        sys.argv[1:] = [
            "SixCars.test_" + case
            for case in (
                "early_runtime_failure",
                "terminal_priority",
                "last_tick_evidence",
                "watchdog_boundary",
                "image_prerequisites",
                "single_leaderboard",
                "order",
                "deadline",
                "validation",
                "software_renderer_rejected",
                "driver_channels",
            )
        ]
    unittest.main(verbosity=2)
