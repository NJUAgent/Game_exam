"""Scoring regression tests independent of the game installation."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'game_first_exam/runtime'))
from game_first_exam.benchmarks.vgc.adapter import Adapter, initial_fingerprint
from game_first_exam.benchmarks.vgc.metric_rules import validate_metrics
from game_first_exam.benchmarks.vgc.instance_schema import validate


class Scoring(unittest.TestCase):
    def test_frozen_matchups(self):
        tasks = sorted((ROOT / 'game_first_exam/tasks/vgc').glob('*/tests/instance.json'))
        self.assertEqual(len(tasks), 18)
        for path in tasks:
            with self.subTest(task=path.parents[1].name):
                instance = json.loads(path.read_bytes())
                sim = path.parents[1] / 'environment/sim/instance.json'
                validate(instance)
                instruction = (path.parents[1] / 'instruction.md').read_text(encoding='utf-8')
                self.assertNotIn('Team preview is automatic', instruction)
                self.assertIn('select_leads', instruction)
                self.assertIn('select_reserves', instruction)
                if instance['opponent_policy'] in {'sp', 'sp16', 'bcsp', 'bcsp16'}:
                    self.assertIn('frozen local opponent', instruction)
                    self.assertNotIn('self-play', instruction)
                for field, value in [('family', 'vs-unknown'), ('num_heldout_teams', 0)]:
                    with self.assertRaises(ValueError):
                        validate({**instance, field: value})
                self.assertEqual(instance, json.loads(sim.read_bytes()))
                self.assertEqual(initial_fingerprint(instance), instance['initial_state_sha256'])

    def test_oracle_targets(self):
        import ast

        solutions = list((ROOT / "game_first_exam/tasks/vgc").glob("*/solution/solve.sh"))
        self.assertEqual(len(solutions), 18)
        scripts = {p.read_text(encoding="utf-8") for p in solutions}
        self.assertEqual(len(scripts), 1)
        # Exercise only the reference player's pure ordering function.
        program = scripts.pop().split("<<'PYCODE'\n")[1].split("\nPYCODE")[0]
        module = ast.parse(program)
        module.body = [node for node in module.body if isinstance(node, ast.FunctionDef)
                       and node.name == "priority"]
        scope = {}
        exec(compile(module, "<reference priority>", "exec"), scope)
        foes = [dict(hp_fraction=1.0, fainted=False), dict(hp_fraction=0.3, fainted=False)]

        def choose(options):
            return min(options, key=lambda a: scope["priority"](a, foes))

        ally = "7: /choose move crunch -2"
        enemy = "10: /choose move crunch 1"
        weak = "11: /choose move crunch 2"
        other = "14: /choose move protect"
        switch = "3: /choose switch Rotom"
        self.assertEqual(choose([ally, switch, other, enemy, weak]), weak)
        foes[1] = None
        self.assertEqual(choose([ally, weak, enemy]), enemy)
        self.assertEqual(choose([ally, other]), other)
        self.assertEqual(choose([ally, switch]), switch)
        self.assertEqual(choose([ally]), ally)
        self.assertEqual(choose(["1: select rotom", "2: select milotic"]), "1: select rotom")

    def test_repeated_schedule(self):
        from scripts.vgc_repeated import aggregate, catalog

        self.assertEqual(len(catalog(False)), 18)
        self.assertEqual(len(catalog(True)), 16)
        tasks = {"single": ("original", {"games_per_episode": 1, "team_source": "fixed"}),
                 "series": ("original", {"games_per_episode": 5, "team_source": "heldout"})}
        reports = []
        for name, (_, instance) in tasks.items():
            n = instance["games_per_episode"]
            for i in range(20 // n):
                won = i % 2
                battle = dict(team_order=[1, 3, 4, 6], truncated=False,
                              outcome="win" if won else "loss")
                metrics = dict(games_played=n, wins=won*n, win=won, completion_score=100*won,
                               native_steps=3*n, native_return=0,
                               battle_results=[dict(battle, end_step=3*(j+1)) for j in range(n)])
                trial = dict(trial=f"{name}-{i}", task=name, digest="staged", benchmark="vgc",
                             agent_type="coding", agent_info={}, conditions={"mode": "standard", **instance},
                             primary_metric="win", primary_score=won, observation_profile="state-json-v2",
                             valid=True, score_valid=True, evidence_complete=True, steps=n*6,
                             success=won, native_metrics=metrics, **{"return": 0})
                record = dict(digest="staged", instruction=dict(exam_digest="original"))
                reports.append(dict(harbor_version="0.31.0", expected_trials=1, trials=[trial],
                                    agent="oracle", model=None, complete=True, score_complete=True,
                                    require_isolation=True, evidence_complete=True, tasks={name: record}))
        result = aggregate(reports, tasks)
        self.assertEqual(result["macro_by_format"], {"fixed/1": 0.5, "heldout/5": 0.5})
        self.assertEqual(result["tasks"]["series"]["wins"], 10)
        self.assertAlmostEqual(result["tasks"]["single"]["wilson95"][0], 0.2993, places=4)
        for rows in (reports[:-1], reports + reports[:1],
                     [*reports[:-1], dict(reports[-1], model="changed")],
                     [*reports[:-1], dict(reports[-1], complete=False)]):
            with self.assertRaises(ValueError):
                aggregate(rows, tasks)

    def test_sources(self):
        import hashlib
        import zipfile
        bench = ROOT / "game_first_exam/benchmarks/vgc"
        source = json.loads((bench / "SOURCE.json").read_bytes())
        self.assertEqual(set(source["models"]), {p.name for p in (bench / "models").glob("*.zip")})
        for name, spec in source["models"].items():
            self.assertEqual(hashlib.sha256((bench / "models" / name).read_bytes()).hexdigest(),
                             spec["sha256"])
            with zipfile.ZipFile(bench / "models" / name) as archive:
                metadata = json.loads(archive.read("data"))
            self.assertIs(metadata["policy_kwargs"]["choose_on_teampreview"], True)
            spaces = metadata["observation_space"]["spaces"]
            self.assertIn("(6936,), float32", spaces)
            self.assertIn("(214,), int64", spaces)
        self.assertEqual(hashlib.sha256((bench / "vgc_bench/src/policy_player.py").read_bytes()).hexdigest(),
                         "3c8cefbdea8d68a6504d9dd5fbf97a2d689b80cecb3e7522d67138b8b129d86f")

    def test_local_checkpoint_provenance(self):
        import hashlib
        import zipfile

        bench = ROOT / "game_first_exam/benchmarks/vgc"
        source = json.loads((bench / "SOURCE.json").read_bytes())
        local = source["local_checkpoints"]
        self.assertEqual(local["reference_only"]["commit"], source["commit"])
        self.assertIsNone(local["unverified"]["training_seed"])
        self.assertIn(local["model_index"]["revision"], source["models"]["bc_100.zip"]["source"])
        opponents = {"sp2.zip": "sp", "bcsp2.zip": "bcsp", "sp16.zip": "sp16", "bcsp16.zip": "bcsp16"}
        self.assertEqual(set(source["models"]), set(opponents) | {"bc_100.zip"})
        for name, opponent in opponents.items():
            with self.subTest(name=name):
                spec = source["models"][name]
                self.assertEqual(spec["source"], "local_checkpoints")
                self.assertEqual(spec["opponent"], opponent)
                self.assertEqual(spec["reported_team_count"], 16 if "16" in name else 2)
                path = bench / "models" / name
                data = path.read_bytes()
                header = f"blob {len(data)}\0".encode()
                self.assertEqual(hashlib.sha1(header + data).hexdigest(), spec["git_blob"])
                # Read JSON and hash the stored policy without loading pickled objects.
                with zipfile.ZipFile(path) as archive:
                    meta = json.loads(archive.read("data"))
                    self.assertEqual(archive.read("_stable_baselines3_version").decode(),
                                     local["stable_baselines3"])
                    self.assertEqual(hashlib.sha256(archive.read("policy.pth")).hexdigest(),
                                     spec["policy_sha256"])
                self.assertIsNone(meta["seed"])
                self.assertEqual(set(spec["saved_run"]),
                                 {"tensorboard_log", "_total_timesteps", "num_timesteps", "_n_updates"})
                for key, value in (local["saved_settings"] | spec["saved_run"]).items():
                    self.assertEqual(meta[key], value, key)

    def test_download_paths_and_reference_teams(self):
        import hashlib
        import random
        import zipfile

        bench = ROOT / "game_first_exam/benchmarks/vgc"
        src = json.loads((bench / "SOURCE.json").read_bytes())
        reference = src["local_checkpoints"]["reference_only"]

        def digest(paths):
            h = hashlib.sha256()
            for path in paths:
                content = (bench / path).read_bytes().replace(b"\r\n", b"\n")
                h.update(f"{path.as_posix()}\n{hashlib.sha256(content).hexdigest()}\n".encode())
            return h.hexdigest()

        pools = []
        for reg in ("reg_ma", "reg_mb"):
            paths = sorted((p.relative_to(bench) for p in (bench / "teams" / reg).rglob("*.txt")),
                           key=lambda p: p.parts)
            self.assertEqual(reference["pools"][reg], {"count": len(paths), "sha256": digest(paths)})
            pools.append(paths)
        # Run labels transcribed from the retained download records. The
        # training checkout is lost, so only test the conditional reconstruction.
        for name, run in {"bcsp2.zip": 1, "bcsp16.zip": 2, "sp2.zip": 2, "sp16.zip": 1}.items():
            with self.subTest(name=name):
                spec = src["models"][name]
                download = spec["download"]
                self.assertEqual(download["run_id_from_path"], run)
                with zipfile.ZipFile(bench / "models" / name) as archive:
                    meta = json.loads(archive.read("data"))
                self.assertEqual(download["start_time_ns"], str(meta["start_time"]))
                saves = meta["tensorboard_log"].replace("/logs_", "/saves_")
                count = spec["reported_team_count"]
                self.assertEqual(download["checkpoint_path"],
                                 f"{saves}/reg_all/{count}_teams/seed{run}/{meta['num_timesteps']}.zip")
                selected = []
                for pool in pools:
                    shuffled = pool.copy()
                    random.Random(run).shuffle(shuffled)
                    selected.extend(shuffled[:count // 2])
                self.assertEqual(spec["reference_reconstruction"], {
                    "global_seed": run, "team_ids": [p.as_posix() for p in selected],
                    "team_sha256": digest(selected),
                })

    def test_series(self):
        a = Adapter.__new__(Adapter)
        a._games_per_episode = 5
        a.steps = 10
        a.return_ = 0.0
        a._write_replay_log = lambda: None
        for a._completed, a._wins in [(0, 0), (3, 2), (3, 3), (5, 2), (5, 3), (5, 5)]:
            with self.subTest(played=a._completed, wins=a._wins):
                a._results = [dict(end_step=2 * (i + 1), team_order=[3, 2, 5, 6], truncated=False,
                                   outcome='win' if i < a._wins else 'loss')
                              for i in range(a._completed)]
                final = dict(success=a.success(), terminated=a._completed == 5,
                             metrics=a.metrics(), truncated=False, steps=20 if a._completed == 5 else 21, **{'return': 0.0})
                self.assertEqual(a.success(), a._wins >= 3)
                self.assertEqual(final['metrics']['games_played'], a._completed)
                self.assertEqual(final['metrics']['completion_score'], 20 * a._wins)
                validate_metrics(final, {'games_per_episode': 5})
                final['metrics']['wins'] += 1
                with self.assertRaises(ValueError):
                    validate_metrics(final, {'games_per_episode': 5})

    def test_native_draw_and_incomplete_joint_order(self):
        final = dict(success=False, terminated=False, truncated=True, steps=4,
                     metrics=dict(native_steps=2, native_return=0.0, wins=0, games_played=1,
                                  win=0, completion_score=0,
                                  battle_results=[dict(end_step=2, team_order=[1, 2, 3, 4], outcome='draw', truncated=True)]))
        final['return'] = 0.0
        validate_metrics(final, {'games_per_episode': 1})
        final['steps'] = 5
        with self.assertRaises(ValueError):
            validate_metrics(final, {'games_per_episode': 1})

    def test_switch_conflict_is_atomic(self):
        from types import SimpleNamespace
        from unittest.mock import Mock

        def order(actions, battle, strict):
            self.assertTrue(strict)
            if actions[0] == actions[1]:
                raise ValueError('duplicate switch')

        a = Adapter.__new__(Adapter)
        a._DoublesEnv = SimpleNamespace(get_action_mask_individual=lambda b, i: [0, 1, 1],
                                         action_to_order=order)
        a.env = SimpleNamespace(env=SimpleNamespace(agent1_to_move=True), step=Mock())
        a.battle, a._pending, a._slot, a.steps, a.ended = SimpleNamespace(teampreview=False), [], 0, 0, False
        a.step('1')
        self.assertEqual(a._legal_actions(), [2])
        self.assertFalse(a.is_legal_action('1'))
        self.assertTrue(a.is_legal_action('2'))
        with self.assertRaises(ValueError):
            a.step('1')
        # Even a stale listing cannot override the check before submission.
        a._legal_actions = lambda: [1, 2]
        with self.assertRaises(ValueError):
            a.step('1')
        self.assertEqual((a._pending, a._slot, a.steps), ([1], 1, 0))
        a.env.step.assert_not_called()

    def test_single_battle(self):
        final = dict(success=True, terminated=True, truncated=False, steps=4, **{'return': 0.0},
                     metrics=dict(native_steps=2, native_return=0.0, wins=1, games_played=1,
                                  win=1, completion_score=100,
                                  battle_results=[dict(end_step=2, team_order=[1, 2, 3, 4], outcome='win', truncated=False)]))
        validate_metrics(final, {'games_per_episode': 1})
        row = final['metrics']['battle_results'][0]
        for key, value in [('outcome', 'loss'), ('end_step', 1), ('truncated', True),
                           ('team_order', [1, 2, 2, 4]), ('team_order', [0, 2, 3, 4]),
                           ('team_order', [True, 2, 3, 4]), ('team_order', [1, 2])]:
            original = row[key]
            row[key] = value
            with self.assertRaises(ValueError):
                validate_metrics(final, {'games_per_episode': 1})
            row[key] = original
        final['metrics']['completion_score'] = 80
        with self.assertRaises(ValueError):
            validate_metrics(final, {'games_per_episode': 1})


if __name__ == '__main__':
    unittest.main()
