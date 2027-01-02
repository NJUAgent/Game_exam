"""Frozen modes, dedicated controller boundaries and model-free action checks."""
import base64
from collections import Counter
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import tomllib
import unittest
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from agents.direct.gameplay import play
from benchmark_tools.direct_binding import consistent_jobs, exam_digest, executed_as
from game_exams import load_exam
from game_instructions import target, validate_target
from game_network import stage
from game_preflight import validate_task
import task_conventions as tc

DIRECT = "agents.direct.agent:DirectModelAgent"
PAIRED = "collab_direct:PairedDirect"
GAMES = {
    "factorio": (5, 0),
    "collab-overcooked": (10, 0), "fm-bench": (5, 0), "gtagym": (0, 60),
    "little-alchemy2": (5, 0), "machiavelli": (5, 0), "mazebench": (1, 1),
    "openra-rl": (1, 0), "openttd": (13, 0), "towermind": (25, 25),
}


GAMES = {name: counts for name, counts in GAMES.items()
         if (ROOT / "configs/game_suites" / (name + "-exam.toml")).is_file()}


def player(benchmark):
    path = ROOT / "game_first_exam/benchmarks" / benchmark / "direct_player.py"
    spec = importlib.util.spec_from_file_location(benchmark + "_player", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def who(name, mode):
    if mode == "coding":
        return target("collab_codex:PairedCodex" if name == "collab-overcooked" else "codex")
    return target(PAIRED if name == "collab-overcooked" else DIRECT,
                  kwargs={"input_mode": "image" if mode == "direct_vlm" else "text"})


class FrozenModes(unittest.TestCase):
    def test_every_delivery_and_one_reconstruction_per_mode(self):
        self.assertTrue(GAMES)
        for suite, (text, image) in GAMES.items():
            cfg = ROOT / "configs/game_suites" / (suite + "-exam.toml")
            totals = Counter()
            for index, row in enumerate(tomllib.loads(cfg.read_text())["tasks"]):
                exam = load_exam(tc.task_dir(row["name"]))
                routes = exam.agent_instructions["by_type"]
                self.assertEqual(routes["coding"], "instruction.md")
                for mode in ("coding", "direct_llm", "direct_vlm"):
                    if mode not in routes:
                        with self.assertRaises(ValueError):
                            validate_target(exam, who(suite, mode))
                        continue
                    agent = who(suite, mode)
                    totals[mode] += 1
                    validate_target(exam, agent)
                    if index:
                        continue
                    with self.subTest(suite=suite, mode=mode), tempfile.TemporaryDirectory() as root:
                        task = stage(exam.path, Path(root), "restricted", instruction_target=agent)
                        delivery = validate_task(row, task, prepared=True)
                        self.assertEqual(exam.instance, delivery.instance)
                        self.assertFalse((task / "instructions").exists())
                        body = (exam.path / routes[mode]).read_text().split("## External material")[0]
                        self.assertTrue((task / "instruction.md").read_text().startswith(body.strip()))
                        ref = dict(name=exam.name, path=str(task), digest=tc.digest(task))
                        self.assertEqual(exam_digest(ref), tc.digest(exam.path))
                        sim = (task / "environment/docker-compose.yaml").read_text()
                        if mode != "coding" and suite in ("towermind", "mazebench", "gtagym", "openra-rl"):
                            self.assertEqual(sim.count("GAME_DIRECT_VIEW: " + mode), 1)
                        else:
                            self.assertNotIn("GAME_DIRECT_VIEW", sim)
                        if suite == "openra-rl":
                            seconds = 1800 if mode == "coding" else 12000
                            self.assertEqual(delivery.config["agent"]["timeout_sec"], seconds)
                            self.assertIn(f'RCB_WALL_CLOCK_S: "{seconds}"', sim)
            self.assertEqual(totals, Counter(coding=max(text, image), direct_llm=text, direct_vlm=image))

    def test_cannot_relabel_or_mix_trials(self):
        for suite, (text, image) in GAMES.items():
            path = ROOT / "configs/game_suites" / (suite + "-exam.toml")
            source = tc.task_dir(tomllib.loads(path.read_text())["tasks"][0]["name"])
            with self.subTest(suite=suite), tempfile.TemporaryDirectory() as root:
                jobs = []
                for kind in ("coding", "direct_llm" if text else "direct_vlm"):
                    job = Path(root) / kind
                    jobs.append(job)
                    agent = who(suite, kind)
                    task = stage(source, job / "tasks", "restricted", instruction_target=agent)
                    mode = "image" if kind == "direct_vlm" else "text"
                    cfg = (dict(name=agent.agent_id) if kind == "coding" else
                           dict(import_path=agent.agent_id, kwargs=dict(input_mode=mode)))
                    record = {"trials": [dict(task=dict(path=str(task)), agent=cfg)]}
                    (job / "lock.json").write_text(json.dumps(record))
                    self.assertEqual(consistent_jobs([job]), [job])
                with self.assertRaisesRegex(ValueError, "Mixed"):
                    consistent_jobs(jobs)
                cfg["kwargs"]["input_mode"] = "image" if text else "text"
                (job / "lock.json").write_text(json.dumps(record))
                with self.assertRaises(ValueError):
                    consistent_jobs([job])

    def test_runtime_identity(self):
        agent = dict(import_path=DIRECT, model_name="openai/gpt-4.1-mini")
        info = dict(name="direct-model", model_info=dict(name="gpt-4.1-mini", provider="openai"))
        self.assertTrue(executed_as(agent, info))
        self.assertFalse(executed_as(agent, dict(info, name="codex")))
        self.assertFalse(executed_as(agent, dict(info, model_info=dict(name="other"))))


class Decisions(unittest.TestCase):
    def replay(self, benchmark, mode, states, actions, *, extra=None):
        plugin = player(benchmark)
        game = Mock()
        spec = dict(protocol="game-standard/2.2", timing="action-stepped",
                    observation_profile=plugin.PROFILE, capabilities={"action_mode": "text"},
                    action_schema={"type": "string", "pattern": ".+", "max_length": 3500})
        game.spec.return_value = {**spec, **(extra or {})}
        views = [dict(step=i, done=False, observation=state, time_left_s=120,
                      steps_remaining=300-i) for i, state in enumerate(states)]
        game.observe.return_value = views[0]
        game.step.side_effect = views[1:] + [dict(step=len(views), done=True)]
        cfg = dict(input_mode=mode, profile=plugin.PROFILE, model_name="mock", controller_sha256="0"*64,
                   instruction="play", timeout=3, max_tokens=256)
        responses = [dict(text=s, model="mock", finish_reason="stop", input_tokens=5,
                          output_tokens=2, cache_tokens=0) for s in actions]
        decide = Mock(side_effect=responses)
        with tempfile.TemporaryDirectory() as d:
            play(game, plugin, cfg, Path(d), decide=decide)
            events = list(map(json.loads, (Path(d) / "direct.jsonl").read_text().splitlines()))
            for event in events:
                if event.get("image"):
                    self.assertTrue((Path(d) / event["image"]).is_file())
        return game, [call.args[1] for call in decide.call_args_list], events

    @unittest.skipUnless("towermind" in GAMES, "suite not installed")
    def test_tower_views(self):
        image = base64.b64encode(b"\x89PNG\r\n\x1a\n").decode()
        for mode in ("text", "image"):
            public = {"Level_Current_Health": 20}
            obs = dict(player=public, image_png_base64=image, hidden_seed=100)
            game, calls, events = self.replay("towermind", mode, [obs]*6, ["0 0 6"]*6)
            self.assertEqual(events[-1]["reason"], "game_done")
            self.assertEqual(game.step.call_count, 6)
            self.assertEqual(len(calls[-1]), 8)
            self.assertNotIn("hidden_seed", str(calls))
            self.assertEqual(str(calls[-1]).count("image_url"), 2 if mode == "image" else 0)

    @unittest.skipUnless("mazebench" in GAMES, "suite not installed")
    def test_maze_image(self):
        image = base64.b64encode(b"\x89PNG\r\n\x1a\n").decode()
        maze = dict.fromkeys(("room", "camera", "game_status", "action_count", "gems_collected",
                              "gems_total", "visited_rooms", "rooms_visited", "last", "error"))
        maze.update(level="secret board", player="secret coordinates", objects="secret objects",
                    image_png_base64=image)
        _, calls, _ = self.replay("mazebench", "image", [maze], ["room HxI"])
        self.assertNotIn("secret", str(calls))

    @unittest.skipUnless("fm-bench" in GAMES, "suite not installed")
    def test_fm_memory_and_invalid_reply(self):
        states = [dict(packet={"stop_id": sid}, reply=None) for sid in ("s1", "s1", "s2")]
        game, calls, events = self.replay("fm_bench", "text", states,
            ['{"tool":"get_draft_pool","args":{}}', '{"tool":"advance","args":{}}', "bad\nreply"],
            extra={"tools": [], "rules": "one stop"})
        self.assertEqual(list(map(len, calls)), [2, 4, 2])
        self.assertNotIn("s1", str(calls[-1]))
        self.assertEqual(game.step.call_count, 2)
        self.assertEqual(events[-1]["reason"], "invalid_action")

    @unittest.skipUnless("openttd" in GAMES, "suite not installed")
    def test_rail_boundaries(self):
        sdk = Mock(schema={"commands": [{"name": "rail.private", "admin_only": True},
                                        {"name": "inspect.towns", "args": [], "doc": ""}]}, order_flags={})
        sdk.state.return_value = {"paused": True}
        company = player("openttd_bench").Company(sdk, 20)
        self.assertEqual(list(company.spec()["commands"]), ["inspect.towns"])
        for cmd in ("rail.private", "sys.status", "finish-all"):
            self.assertIn("error", company.submit(cmd, {}))
        sdk.call.assert_not_called()

    @unittest.skipUnless("collab-overcooked" in GAMES, "suite not installed")
    def test_seat_boundaries(self):
        seat = player("collab_overcooked")
        client = Mock()
        client.observe.return_value = {"done": True, "step": 1}
        seat.Seat(client).step('{"plan":"wait(1)"}', 0, "r1")
        client.step.assert_called_once_with("wait(1)", 0, message="[NOTHING]")
        with self.assertRaises(ValueError):
            seat.validate('{"plan":"wait(1)","role":"Chef"}')


if __name__ == "__main__":
    unittest.main()
