"""Live tests against the bundled upstream worker. No model or hosted service."""
import copy
import hashlib
import json
import re
import tomllib
from pathlib import Path
import sys
import tempfile
import unittest

import imageio.v2 as imageio

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / path) for path in ("scripts", "game_first_exam/runtime",
                                               "game_first_exam/benchmarks/hsplines")]
import files_image
from adapter import Adapter
from city_tools import buildable, tiles
from game_schemas import register_schemas
from grade import grade
from hsplines_rankings import AUDIT_FILES, rankings, trial_row
from metric_rules import validate_metrics
from server import Game, EnvironmentFault

register_schemas()
TASKS = ROOT / "game_first_exam/tasks/hsplines"


def task(family):
    return TASKS / f"hsplines-{family}-i01-standard"


def instance(family):
    return json.loads((task(family) / "tests/instance.json").read_text())


def submit(game, command):
    return game.submit(dict(action=command, expected_step=game.steps, request_id=str(game.steps)))


def public_digest(obs):
    state = {"stats": obs["stats"], "history": obs["history"], "tiles": tiles(obs)}
    encoded = json.dumps(state, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


class CityTests(unittest.TestCase):
    def game(self, family="starter"):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        config = instance(family)
        game = Game(Adapter(config), config, directory.name, 1200)
        self.addCleanup(game.close)
        self.assertIsNone(game.final)
        return game

    def test_census_history(self):
        engine = Adapter(instance("waterfront"))
        self.addCleanup(engine.close)
        history = engine.observe()["history"]
        self.assertEqual(set(history), {"residential", "commercial", "industrial", "crime", "pollution", "money"})
        for samples in history.values():
            self.assertEqual(samples, [0] * 120)
        engine.step("advance 9")
        self.assertEqual(engine.observe()["history"], history)
        engine.step("advance 1")
        first = engine.observe()["history"]["money"]
        self.assertNotEqual(first[0], 0)
        self.assertEqual(first[1:], [0] * 119)
        engine.step("advance 10")
        self.assertEqual(engine.observe()["history"]["money"][1:], first[:-1])

    def test_shared_city_manual(self):
        source = ROOT / "game_first_exam/benchmarks/hsplines"
        book = source / "city_manual.md"
        manual = book.read_text()
        chapters = re.findall(r"^## (\d+) ", manual, re.M)
        self.assertEqual(chapters, list("1234567"))
        for verb in ("place", "batch", "line", "rect", "tax", "budget", "advance"):
            self.assertIn(f"| `{verb} ", manual)
        for family in ("starter", "waterfront"):
            with self.subTest(family=family):
                directory = task(family)
                prompt = (directory / "instruction.md").read_text()
                self.assertIn("/app/city_manual.md", prompt.split("## Rules")[0])
                self.assertTrue(set(re.findall(r"§(\d+)", prompt)) <= set(chapters))
                copied, errors = files_image.copied_from(directory / "environment/Dockerfile")
                self.assertFalse(errors)
                public = {k: v for k, v in copied.items() if v.is_relative_to(source)}
                self.assertEqual(public, {"/app/city_tools.py": source / "city_tools.py",
                                          "/app/city_manual.md": book})

    def test_coding_interface_and_collection(self):
        from game_exams import load_exam
        from game_instructions import select_instruction, target, validate_target
        from game_schemas import load_contract, load_schema

        for family in ("starter", "waterfront"):
            exam = load_exam(task(family))
            self.assertEqual(exam.agent_instructions, {"by_type": {"coding": "instruction.md"}})
            verifier = (task(family) / "tests/test.sh").read_text()
            self.assertIn("sha256sum " + " ".join(AUDIT_FILES), verifier)
            self.assertIn("> /logs/verifier/hsplines.sha256", verifier)
            self.assertEqual(select_instruction(exam.config, target("codex")), ("agent_type", "instruction.md"))
            self.assertEqual(exam.interface, {**exam.instance["capabilities"], "mode": "standard",
                                             "protocol": "game-standard/2.2", "action_method": "step",
                                             "observation_profile": "public-city-v1"})
            for module, option, value in (("direct.agent:DirectModelAgent", "input_mode", "text"),
                                          ("direct.agent:DirectModelAgent", "input_mode", "image"),
                                          ("cua.agent:CUAAgent", "interface", "canvas"),
                                          ("cua.viewer:ViewerAgent", "interface", "canvas")):
                with self.assertRaisesRegex(ValueError, "dedicated"):
                    validate_target(exam, target("agents." + module, kwargs={option: value}))
            contract = load_contract("hsplines")
            schema = load_schema("hsplines")
            options = dict(images=files_image.binding_index(), schema_file=Path(schema.__file__))
            contract.validate_layout(exam, schema, **options)
            sim = exam.config["verifier"]["collect"][-1]
            command = sim["command"]
            for field in ("collection.ready", "/srv/demo.py", "timeout -k 5 540"):
                sim["command"] = command.replace(field, "unexpected")
                with self.assertRaises(ValueError):
                    contract.validate_layout(exam, schema, **options)

    def test_public_instructions(self):
        templates = []
        for family in ("starter", "waterfront"):
            directory = task(family)
            config = instance(family)
            budget = tomllib.loads((directory / "task.toml").read_text())["agent"]["timeout_sec"]
            text = (directory / "instruction.md").read_text()
            months = f"{config['horizon_months']} simulated months"
            commands = f"{config['max_steps']} commands"
            headings = re.findall(r"^#{2,3} (.+)$", text, re.M)
            self.assertEqual(headings, ["Rules", "Scoring", "Client (`/app/game_client.py`)", "Observations",
                                        "Actions and feedback", "External material", "Resources", "Time limit"])
            self.assertIn(months, text)
            self.assertIn(commands, text)
            self.assertIn(f"{budget:g} seconds", text)
            public = text + "\n" + (ROOT / "game_first_exam/benchmarks/hsplines/city_manual.md").read_text()
            self.assertNotRegex(public, r"(?i)\b(seed|oracle|fingerprint|rng|sha256)\b|/srv/|/tests/|/solution/")
            self.assertNotIn(config["initial_state_sha256"], public)
            self.assertNotIn(config["engine_commit"], public)
            for command in json.loads((directory / "solution/actions.json").read_text()):
                if command.startswith(("place ", "batch ", "line ", "rect ")):
                    self.assertNotIn(command, public)
            example, = re.findall(r"~~~python\n(.*?)~~~", text, re.DOTALL)
            compile(example, "instruction.md", "exec")
            templates.append(text.replace(family, "FAMILY").replace(months, "MONTHS").replace(commands, "STEPS"))
        self.assertEqual(*templates)

    def test_placement_and_power_feedback(self):
        for family in ("starter", "waterfront"):
            with self.subTest(family=family):
                game = self.game(family)
                city = game.observe()["observation"]
                x, y = buildable(city, "residential", limit=3)[0]
                placed = submit(game, f"place residential {x} {y} brp")["observation"]
                feedback = placed["feedback"]
                self.assertTrue(feedback["success"])
                power = next(a for a in feedback["auto_actions"] if a["type"] == "power_line")
                self.assertTrue(power["failed"])
                self.assertEqual(power["reason"], "no_powered_tile_reachable")
                self.assertEqual(placed["stats"]["funds"], city["stats"]["funds"] - feedback["cost"])
                self.assertEqual(placed["months_remaining"], city["months_remaining"])
                census = submit(game, "advance 1")["observation"]["stats"]["census"]
                self.assertEqual((census["poweredZoneCount"], census["unpoweredZoneCount"]), (0, 1))

    def test_annual_maintenance(self):
        # Identical road costs, but the small Starter city has no taxable population yet.
        for family, charge in (("starter", 0), ("waterfront", 7)):
            with self.subTest(family=family):
                game = self.game(family)
                for action in json.loads((task(family) / "solution/actions.json").read_text()):
                    if action.startswith("advance "):
                        break
                    submit(game, action)
                funds = submit(game, "tax 0")["observation"]["stats"]["funds"]
                before = submit(game, "advance 11")["observation"]["stats"]
                self.assertEqual(before["funds"], funds)
                after = submit(game, "advance 1")["observation"]["stats"]
                self.assertEqual(after["budget"]["roadMaintenanceBudget"], 7)
                self.assertEqual(after["budget"]["cashFlow"], -charge)
                self.assertEqual(after["funds"], funds - charge)

    def test_native_reference(self):
        # Direct HeadlessGame.fromSeed + 20 individual placements + annual tick(12).
        # Each checkpoint includes sha256(JSON.stringify(getMap().tiles))[:12].
        # Hash the concatenated public_digest values, including the initial snapshot.
        # Reproduce directly by calling getFullStats, getCensusHistory and getMap after
        # each group of placements and tick(12) + getStats after each advance.
        digests = {"starter": "a406f0a8f558ce0f4ffd20c4157bf5463c562c3ccc9f58fc9aea9288d396680c",
                   "waterfront": "44836815c819abf0c9227982c4e9ee8d89981d52c8e711b130090e427dcf7057"}
        traces = {"starter": {12: (200, 785, 16558, "41f8d2b2c3b1")},
                  "waterfront": {12: (20, 500, 16565, "e0ac87d1193b"),
                                 60: (620, 777, 16584, "29bf0b1ba262"),
                                 120: (800, 773, 16694, "c778527140ca")}}
        for family, checkpoints in traces.items():
            for repeat in range(3):
                game = self.game(family)
                actions = json.loads((task(family) / "solution/actions.json").read_text())
                hashes = [public_digest(game.adapter.observe())]
                for action in actions:
                    before = game.adapter.fingerprint()
                    for _ in range(repeat):
                        game.adapter.frame()
                        game.observe()
                        game.adapter.observe()["stats"]["population"] = -1
                        game.spec()
                    self.assertEqual(before, game.adapter.fingerprint())
                    obs = submit(game, action)["observation"]
                    hashes.append(public_digest(obs))
                    stats = obs["stats"]
                    c = stats["census"]
                    self.assertEqual(stats["population"], 20 * (c["resPop"] + 8 * (c["comPop"] + c["indPop"])))
                    self.assertEqual(stats["isPowered"], c["poweredZoneCount"] > 0)
                    self.assertEqual(game.reward, stats["population"])
                    self.assertEqual(game.terminated, obs["months_remaining"] == 0)
                    month = stats["cityTime"] // 4
                    if month in checkpoints:
                        data = json.dumps(tiles(obs), separators=(",", ":")).encode()
                        self.assertEqual((stats["population"], stats["score"], stats["funds"],
                                          hashlib.sha256(data).hexdigest()[:12]), checkpoints[month])
                self.assertEqual(hashlib.sha256("".join(hashes).encode()).hexdigest(), digests[family])
                self.assertEqual(grade(game.final, game.instance, validate_metrics)["success"], 1)
                with self.assertRaises(ValueError):
                    submit(game, "advance 1")
                with imageio.get_reader(game.output / "replay.mp4") as reader:
                    self.assertEqual(reader.count_frames(), len(actions) + 1)
                for field in ("city_score", "population", "funds", "months", "horizon_completed"):
                    forged = copy.deepcopy(game.final)
                    forged["metrics"][field] += 1
                    with self.assertRaises(ValueError):
                        grade(forged, game.instance, validate_metrics)
                game.close()

    def test_empty_roads_and_early_exit(self):
        for command in (None, "line road 0 0 69 0"):
            game = self.game()
            if command:
                submit(game, command)
            obs = submit(game, "advance 24")["observation"]
            self.assertEqual(obs["feedback"]["months_advanced"], 12)
            self.assertEqual(obs["stats"]["funds"], 18898 if command else 20000)
            verdict = grade(game.final, game.instance, validate_metrics)
            self.assertEqual((verdict["success"], verdict["primary_score"],
                              verdict["native_metrics"]["city_score"]), (1, 0, 500))
        for reason in ("agent_finished", "time_limit"):
            game = self.game("waterfront")
            for action in json.loads((task("waterfront") / "solution/actions.json").read_text())[:5]:
                submit(game, action)
            if reason == "time_limit":
                game.started -= 1201
                game.check_time()
            else:
                game.close()
            self.assertEqual(game.final["reason"], reason)
            result = grade(game.final, game.instance, validate_metrics)
            self.assertEqual((result["success"], result["primary_score"], result["native_metrics"]["months"]),
                             (0, 20, 12))

    def test_command_limit(self):
        game = self.game()
        for _ in range(game.max_steps):
            submit(game, "tax 9")
        self.assertEqual(game.final["reason"], "step_limit")
        result = grade(game.final, game.instance, validate_metrics)
        self.assertEqual((result["success"], result["native_metrics"]["city_score"]), (0, 500))

    def test_insolvency(self):
        game = self.game()
        submit(game, "batch nuclear 4 4;nuclear 10 4;nuclear 16 4;nuclear 22 4")
        submit(game, "advance 11")
        self.assertIsNone(game.final)
        submit(game, "advance 1")
        verdict = grade(game.final, game.instance, validate_metrics)
        self.assertTrue(verdict["native_metrics"]["bankrupt"])
        self.assertEqual(verdict["success"], 0)

    def test_commands_and_idempotency(self):
        game = self.game()
        initial = game.observe()["observation"]
        self.assertEqual(set(initial), {"stats", "history", "feedback", "width", "height", "map",
                                        "months_remaining", "zero_funds_months"})
        self.assertIn((4, 4), buildable(initial, "coal", None))
        self.assertLess(max(tiles(initial)), 1024)
        for cmd in ("reset", "advance 0", "advance 25", "place road 120 0", "place airport 0 100",
                    "tax 21", "budget 101 0 0", "batch " + ";".join(["road 1 1"] * 51), "tax 1\nadvance 1"):
            with self.assertRaises(ValueError):
                submit(game, cmd)
        self.assertEqual(game.steps, 0)
        cmd = "batch coal 4 4;coal 4 4;road 20 4"
        response = submit(game, cmd)
        self.assertEqual(response, game.submit(dict(action=cmd, expected_step=0, request_id="0")))
        self.assertEqual(game.steps, 1)
        feedback = response["observation"]["feedback"]
        self.assertEqual([r["success"] for r in feedback["results"]], [True, False])
        self.assertEqual(feedback["total_cost"], 3000)
        self.assertFalse(submit(game, "place airport 119 99 brp")["observation"]["feedback"]["success"])
        self.assertTrue(submit(game, "place residential 10 4 brp")["observation"]["feedback"]["auto_actions"])
        self.assertEqual(submit(game, "rect road 20 20 3 3")["observation"]["feedback"]["tiles_attempted"], 8)
        submit(game, "tax 12")
        budget = submit(game, "budget 20 60 100")["observation"]["stats"]["budget"]
        self.assertEqual([budget[k] for k in ("taxRate", "firePercent", "policePercent", "roadPercent")],
                         [12, 20, 60, 100])

    def test_worker_fault(self):
        game = self.game()
        game.adapter.proc.kill()
        game.adapter.proc.wait()
        with self.assertRaises(EnvironmentFault):
            submit(game, "tax 12")
        self.assertFalse(grade(game.final, game.instance, validate_metrics)["result_valid"])

    def test_demo_replay(self):
        from demo import generate
        game = self.game()
        commands = ["budget 20 70 90", "tax 3", "place coal 4 4", "line wire 11 4 7 4",
                    "batch residential 13 4;commercial 16 4;industrial 19 4",
                    "rect road 11 6 9 5", "rect rail 119 99 3 2", "place airport 119 99 brp",
                    "batch road 0 0 b;wire 5 5;park 3 3", "advance 24"]
        with self.assertRaises(ValueError):
            submit(game, "reset")
        for command in commands:
            submit(game, command)
        from unittest.mock import patch
        from demo import replay
        from demo_view import View

        states, final = replay(game.instance, game.output)
        view = View(states, game.instance, final)
        with patch.object(view, "txt", wraps=view.txt) as labels:
            view.render(6)
            view.render(7)
        titles = [call.args[2] for call in labels.call_args_list]
        self.assertIn("矩形边框 · 道路", titles)
        self.assertIn("施工失败，矩形超出地图", titles)
        data = game.output
        before = {p: p.read_bytes() for p in data.iterdir() if p.is_file()}
        out = data / "demo"
        info = generate(game.instance, data, out)
        self.assertEqual(info["status"], "ok", info)
        self.assertEqual(info, json.loads((out / "demo.json").read_text()))
        self.assertTrue(info["completed"])
        self.assertEqual([step["command"] for step in info["timeline"]], ["observe"] + commands)
        self.assertEqual([step["step"] for step in info["timeline"]], list(range(len(commands) + 1)))
        last = info["timeline"][-1]
        self.assertEqual(last["elapsed_months"], 12)
        for key in ("population", "city_score", "funds"):
            self.assertEqual(last[key], game.final["metrics"][key])
        self.assertEqual(last["start_s"] + last["duration_s"], info["duration_s"])
        with imageio.get_reader(out / info["video"]) as reader:
            self.assertEqual(reader.count_frames(), info["duration_s"])
            self.assertEqual(reader.get_data(0).shape, (1080, 1920, 3))
        self.assertEqual(imageio.imread(out / info["poster"]).shape, (1080, 1920, 3))
        for path, content in before.items():
            self.assertEqual(path.read_bytes(), content)
        trace = data / "episode.jsonl"
        events = trace.read_text().splitlines()
        step = next(i for i, e in enumerate(events) if json.loads(e)["event"] == "step")
        events[step] = json.dumps(dict(json.loads(events[step]), state_sha256="bad"))
        trace.write_text("\n".join(events) + "\n")
        info = generate(game.instance, data, data / "rejected")
        self.assertEqual(info["status"], "error")
        self.assertIn("state mismatch", info["message"])
        self.assertFalse((data / "rejected/replay.slow.mp4").exists())
        self.assertEqual(grade(game.final, game.instance, validate_metrics)["success"], 1)

    def test_demo_early_exit_and_render_error(self):
        from unittest.mock import patch
        from demo import generate
        from demo_view import viewport

        game = self.game("waterfront")
        game.finalize("agent_finished")
        result = generate(game.instance, game.output, game.output / "demo")
        self.assertEqual(result["status"], "ok", result)
        self.assertEqual(len(result["timeline"]), 1)
        self.assertFalse(result["completed"])
        self.assertEqual(result["reason"], "agent_finished")
        with patch("demo.encode", side_effect=RuntimeError("encoder unavailable")):
            failure = generate(game.instance, game.output, game.output / "failed")
        self.assertEqual(failure["status"], "error")
        self.assertEqual(grade(game.final, game.instance, validate_metrics)["success"], 0)
        self.assertEqual(viewport([{"cmd": "batch park 1 1;road 119 99"}]), (0, 0, 7))
        x, y, scale = viewport([{"cmd": "place nuclear 108 90 b"}])
        self.assertEqual(scale, 20)
        self.assertTrue(x <= 108 < x + 60 and y <= 90 < y + 37)
        for family in ("starter", "waterfront"):
            config = tomllib.loads((task(family) / "task.toml").read_text())
            self.assertIn({"source": str(Path("/data") / "demo") + "/", "service": "sim"}, config["artifacts"])
            hook = config["verifier"]["collect"][-1]
            self.assertEqual(hook["service"], "sim")
            self.assertLess(hook["command"].index("collection.ready"), hook["command"].index("demo.py"))
            self.assertNotIn("/srv/demo", (task(family) / "environment/Dockerfile").read_text())

    def ranking_trial(self, family, start=1):
        game = self.game(family)
        for action in json.loads((task(family) / "solution/actions.json").read_text()):
            submit(game, action)
        verdict = grade(game.final, game.instance, validate_metrics)
        reward = {k: v for k, v in verdict.items() if isinstance(v, (int, float))}
        peaks = dict(memory_gb=0.01, cpus=0.25, disk_gb=0, processes=2, pids=2, gpu_memory_gb=0)
        reward.update(resource_monitor_missing=0, resource_enforced=0, limits_violation_observed=0)
        reward.update({"peak_" + key: value for key, value in peaks.items()})
        harbor = dict(reward, result_valid=1.0)
        name = task(family).name
        plan = {"task": {"name": name, "path": str(task(family))}}
        root = game.output / "trial"
        (root / "artifacts/data").mkdir(parents=True)
        (root / "verifier").mkdir()
        (root / "lock.json").write_text(json.dumps(plan))
        (root / "artifacts/data/final.json").write_text(json.dumps(game.final))
        (root / "verifier/metrics.json").write_text(json.dumps(verdict))
        limits = json.loads((task(family) / "tests/rcb_limits.json").read_text())
        timing = dict(started=start, ended=start + 10, n_samples=2)
        record = dict(enforced=0, monitor=timing, limits=limits, record_problems=[], tolerance=0.05,
                      peaks=peaks, over_caps=[])
        (root / "verifier/resource_limits.json").write_text(json.dumps(record))
        monitor = root / "artifacts/var/rcb-monitor"
        monitor.mkdir(parents=True)
        summary = dict(format="rcb-monitor/1", sealed=True, scope_seen=True, enforce=0, tolerance=0.05,
                       peaks=peaks, violations=[], limits=limits, **timing)
        (monitor / "summary.json").write_text(json.dumps(summary))
        container = dict(kind="scope", role="main", service="main", cpu=0.25, pids=2)
        samples = [dict(t=t, scope=peaks, containers=[container]) for t in (start, start + 5)]
        (monitor / "samples.jsonl").write_text("".join(json.dumps(s) + "\n" for s in samples))
        (monitor / "events.jsonl").write_text('{"event":"start"}\n{"event":"seal"}\n')
        self.seal_trial(root)

        def timestamp(second):
            return f"1970-01-01T00:00:{second:02d}Z"

        def row(file_rewards, result_rewards):
            (root / "verifier/reward.json").write_text(json.dumps(file_rewards))
            result = {"task_name": name, "verifier_result": {"rewards": result_rewards},
                      "started_at": timestamp(start - 1), "finished_at": timestamp(start + 13),
                      "agent_execution": {"started_at": timestamp(start + 1), "finished_at": timestamp(start + 8)}}
            path = root / "result.json"
            path.write_text(json.dumps(result))
            return trial_row(path, plan, game.instance)

        return root, row, reward, harbor

    @staticmethod
    def seal_trial(root):
        lines = []
        for name in AUDIT_FILES:
            data = (root / "artifacts" / name.lstrip("/")).read_bytes()
            lines.append(f"{hashlib.sha256(data).hexdigest()}  {name}\n")
        (root / "verifier/hsplines.sha256").write_text("".join(lines))

    def test_rankings_reconcile_verifier_and_harbor_rewards(self):
        _, row, reward, harbor = self.ranking_trial("starter")
        self.assertTrue(row(reward, harbor)["completed"])
        for key in ("primary_score", "steps", "return", "success", "result_valid", "infra_error"):
            bad = {**reward, key: reward[key] + 1}
            for source, pair in (("file", (bad, harbor)), ("result", (reward, bad)), ("both", (bad, bad))):
                with self.subTest(key=key, source=source):
                    board = rankings([row(*pair)])
                    self.assertEqual(len(board["invalid"]), 1)
                    self.assertFalse(board["by_population"] or board["by_score"] or board["unfinished"])
        for bad in ({}, dict(reward, primary_score=False), dict(reward, primary_score="0")):
            self.assertIn("error", row(bad, harbor))

    def test_monitor_gaps_exclude_each_city_from_both_rankings(self):
        for family in ("starter", "waterfront"):
            root, row, reward, harbor = self.ranking_trial(family)
            good = row(reward, harbor)
            self.assertTrue(good["completed"] and good["evidence_complete"], good)

            def check(entry, gap):
                self.assertTrue(entry["completed"])
                self.assertFalse(entry["evidence_complete"])
                self.assertIn(gap, entry["evidence_gaps"])
                result = rankings([entry])
                self.assertEqual((result["expected"], result["completed"]), (1, 0))
                self.assertEqual(result["audit_incomplete"], [entry])
                self.assertNotIn("rank", entry)
                for board in ("by_population", "by_score"):
                    self.assertEqual(result[board], [])
                    self.assertEqual(rankings([entry, good])[board], [dict(good, rank=1)])

            with self.subTest(family=family, missing="reward flag"):
                check(row(dict(reward, resource_monitor_missing=1), dict(harbor, resource_monitor_missing=1)),
                      "resource_monitor_missing")
            for relative, gap in (
                ("verifier/resource_limits.json", "resource_record_missing_or_inconsistent"),
                ("verifier/hsplines.sha256", "monitor_artifacts_missing_or_inconsistent"),
                ("artifacts/var/rcb-monitor/samples.jsonl", "monitor_artifacts_missing_or_inconsistent"),
                ("artifacts/var/rcb-monitor/summary.json", "monitor_artifacts_missing_or_inconsistent"),
            ):
                with self.subTest(family=family, missing=relative):
                    path = root / relative
                    original = path.read_bytes()
                    path.unlink()
                    try:
                        check(row(reward, harbor), gap)
                    finally:
                        path.write_bytes(original)

    def test_swapped_monitor_samples_never_rank(self):
        first = self.ranking_trial("starter")
        second = self.ranking_trial("waterfront", start=21)
        relative = "artifacts/var/rcb-monitor/samples.jsonl"
        for (root, row, reward, harbor), donor in ((first, second[0]), (second, first[0])):
            good = row(reward, harbor)
            self.assertTrue(good["evidence_complete"])
            path = root / relative
            original = path.read_bytes()
            receipt = root / "verifier/hsplines.sha256"
            saved = receipt.read_bytes()
            foreign = (donor / relative).read_bytes()
            self.assertEqual(len(original.splitlines()), len(foreign.splitlines()))
            for case in ("foreign", "foreign_rehashed", "same_times_and_peaks", "reordered", "peak"):
                with self.subTest(months=good["months"], case=case):
                    receipt.write_bytes(saved)
                    rows = list(map(json.loads, original.splitlines()))
                    if case == "same_times_and_peaks":
                        rows[0]["scope"]["cpus"] = 0.125
                    elif case == "reordered":
                        rows.reverse()
                    elif case == "peak":
                        rows[0]["scope"]["cpus"] = 0.75
                    path.write_bytes(foreign if case.startswith("foreign") else
                                     b"".join((json.dumps(s) + "\n").encode() for s in rows))
                    # Exercise timing and peak checks independently of the checksum.
                    if case in ("foreign_rehashed", "reordered", "peak"):
                        self.seal_trial(root)
                    bad = row(reward, harbor)
                    board = rankings([bad, good])
                    self.assertEqual(bad["evidence_gaps"], ["monitor_artifacts_missing_or_inconsistent"])
                    self.assertEqual(board["audit_incomplete"], [bad])
                    self.assertNotIn("rank", bad)
                    for key in ("by_population", "by_score"):
                        self.assertEqual(board[key], [dict(good, rank=1)])
            path.write_bytes(original)
            receipt.write_bytes(saved)

    def test_rankings(self):
        audited = dict(evidence_complete=True, evidence_gaps=[])
        rows = [dict(audited, completed=True, population=p, city_score=s)
                for p, s in ((100, 200), (0, 500), (100, 450))]
        top = dict(completed=True, population=999, city_score=999)
        incomplete = [top, dict(top, evidence_complete=False, evidence_gaps=[]),
                      dict(top, evidence_complete=True, evidence_gaps=["agent_version_unknown"])]
        result = rankings(rows + incomplete + [dict(audited, completed=False), dict(error="missing_trial")])
        self.assertEqual([r["rank"] for r in result["by_population"]], [1, 1, 3])
        self.assertEqual([r["population"] for r in result["by_score"]], [0, 100, 100])
        self.assertEqual(result["audit_incomplete"], incomplete)
        self.assertEqual((result["expected"], result["completed"]), (8, 3))
        self.assertEqual((len(result["unfinished"]), len(result["invalid"])), (1, 1))


if __name__ == "__main__":
    unittest.main()
