"""Run with python -m unittest discover -s game_first_exam/benchmarks/codingame."""
import importlib.util
import json
import re
from pathlib import Path
import tempfile
import os
import socket
from types import SimpleNamespace
from unittest.mock import patch

import practice_client
import hashlib
import unittest
from match import score, solo_reward

class Tests(unittest.TestCase):
    def test_native_timeout_diagnostics(self):
        root = Path(__file__).resolve().parents[3]
        spec = importlib.util.spec_from_file_location("codingame_arena", root/"scripts/run_codingame_arena.py")
        arena = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(arena)
        self.assertTrue(arena.native_timeout({"tooltips": [{"text": "Timeout!", "event": 1}]}))
        self.assertTrue(arena.native_timeout({"summaries": ["has not provided 1 lines in time"]}))
        self.assertFalse(arena.native_timeout({"tooltips": [{"text": "Can't visit same location twice."}]}))

    def test_solo_arena_preserves_partial_points_without_scoring_timeout(self):
        root = Path(__file__).resolve().parents[3]
        spec = importlib.util.spec_from_file_location("arena", root / "scripts/run_codingame_arena.py")
        arena = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(arena)
        selenia = {"scores": {"0": 1}, "metadata": '{"points": 900.0}'}
        self.assertEqual(arena.score_solo_game("selenia", selenia, 1000), (900, 0.9))
        self.assertEqual(arena.score_solo_game("selenia", selenia, 500), (900, 1.0))
        timeout = {**selenia, "summaries": ["The player has timed out."]}
        self.assertEqual(arena.score_solo_game("selenia", timeout, 1000), (900, 0.0))

        bender = {"scores": {"0": 1}, "metadata": {"Points": 25}}
        self.assertEqual(arena.score_solo_game("bender", bender, 21), (25, 0.84))
        failed = {**bender, "scores": {"0": 0}}
        self.assertEqual(arena.score_solo_game("bender", failed, 21), (25, 0.0))

    def test_private_solo_manifest_detects_changed_cases(self):
        root = Path(__file__).resolve().parents[3]
        spec = importlib.util.spec_from_file_location("arena", root / "scripts/run_codingame_arena.py")
        arena = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(arena)
        config = {"id": "selenia", "revision": "referee-revision"}
        with tempfile.TemporaryDirectory() as tmp:
            case = Path(tmp) / "case.json"
            case.write_text('{"testIn": "unique input"}')
            entry = {"path": case.name, "sha256": hashlib.sha256(case.read_bytes()).hexdigest(),
                     "target": 1000}
            manifest = case.with_name("manifest.json")
            manifest.write_text(json.dumps({"schema": "codingame-solo-cases/1.0",
                                            "exam": config["id"], "revision": config["revision"],
                                            "cases": [entry]}))
            self.assertEqual(arena.load_solo_schedule(manifest, config), [(case.read_bytes(), 1000)])
            with self.assertRaisesRegex(ValueError, "does not match the native exam"):
                arena.load_solo_schedule(manifest, {**config, "revision": "different"})
            case.write_text('{"testIn": "changed input"}')
            with self.assertRaisesRegex(ValueError, "sealed digest"):
                arena.load_solo_schedule(manifest, config)

    def test_three(self):
        for scores, expected in [([200,100,0],[1,.5,0]),([3,3,0],[.75,.75,0]),([1,1,1],[.5,.5,.5]),([3,0,0],[1,.25,.25])]:
            self.assertEqual([score(scores,i) for i in range(3)],expected)

    def test_tracks(self):
        base=Path(__file__).parent
        profiles=json.loads((base/'tracks.json').read_text())
        exams=json.loads((base/'exams.json').read_text())
        for name,p in profiles.items():
            if name!='one':
                self.assertTrue(all(exams[e]['seats']==p['tested_seats'] for e in p['games']))
                self.assertEqual(p['fixed_opponent_games'],[])
            else:
                self.assertEqual(set(p['fixed_opponent_games']),{e for e in p['games'] if exams[e]['seats']>1})

    def test_task_instructions(self):
        root=Path(__file__).resolve().parents[3]
        spec=importlib.util.spec_from_file_location("codingame_runner",root/"scripts/run_codingame_exam.py")
        runner=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        headings = [
            "## Rules", "## Scoring", "## Client (`codingame-practice`)",
            "### Observations", "### Actions and feedback", "## External material",
            "## Resources", "## Time limit",
        ]
        for exam in runner.EXAMS:
            with self.subTest(exam=exam):
                text = runner.render_instruction(exam, "practice")
                self.assertEqual(re.findall(r"^#{2,3} .+$", text, re.MULTILINE), headings)
                self.assertIn("**Task.**", text)
                self.assertNotIn("{{", text)
                self.assertEqual(text.count("# codingame-practice /app/output/bot.py"), 1)
                self.assertIn("command -v codingame-practice", text)
                self.assertIn("scores[submission_seat]", text)
                has_manual = exam in {"selenia", "kitchen", "locm"}
                self.assertEqual("cat /app/manual.md" in text, has_manual)
                self.assertEqual(runner.manual_path(exam).is_file(), has_manual)
                if has_manual:
                    text += runner.manual_path(exam).read_text()
                self.assertNotIn("{{", text)
                for private_path in ("/opt/codingame", "/submission/", "/tests/", "/wire/",
                                     "/practice-wire/", "docker.sock", "formal_seed", "judging.json"):
                    self.assertNotIn(private_path, text)
        fixed = runner.render_instruction("ants", "practice", fixed_opponents=True)
        self.assertIn("fixed strong opponent", fixed)
        self.assertNotIn("fixed strong opponent", runner.render_instruction("ants", "practice"))
        with self.assertRaises(ValueError):
            runner.render_instruction("knights", "direct")

    def test_offline_manual_packaging(self):
        root = Path(__file__).resolve().parents[3]
        spec = importlib.util.spec_from_file_location("codingame_runner", root / "scripts/run_codingame_exam.py")
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory() as tmp, patch.object(runner, "package_engine"):
            for exam, config in runner.EXAMS.items():
                with self.subTest(exam=exam):
                    task = Path(tmp) / exam
                    options = SimpleNamespace(
                        tournament_authors=True, freeze_solo=True, agent_config=True,
                        agent_base=None, allow_agent_host=None, seabed_cpus=None,
                        formal_schedule={exam: {"styles": config["styles"], "seed": 1}},
                    )
                    runner.make_task(task, Path(tmp), exam, "practice", options)
                    env = task / "environment"
                    manual = env / "manual.md"
                    expected = exam in {"selenia", "kitchen", "locm"}
                    self.assertEqual(manual.exists(), expected)
                    self.assertEqual("COPY manual.md /app/manual.md" in (env / "Dockerfile").read_text(), expected)
                    if expected:
                        self.assertEqual(manual.read_bytes(), runner.manual_path(exam).read_bytes())
                        self.assertEqual(manual.stat().st_mode & 0o777, 0o444)

    def test_practice_child_uses_minimal_environment(self):
        control, referee = socket.socketpair()
        player, seat = socket.socketpair()
        with tempfile.TemporaryDirectory() as tmp, control, referee, player, seat:
            source = Path(tmp) / "bot.py"
            source.write_text(
                "import os\nprint(os.environ['PATH'], 'PRACTICE_TEST_PARENT' in os.environ)\n"
            )
            referee.sendall(b'ready\n{"scores":[1,0]}\n')
            with patch.dict(os.environ, {"PRACTICE_TEST_PARENT": "test"}), patch(
                "practice_client.connect", side_effect=(control, player)
            ):
                practice_client.client(source)
            self.assertEqual(seat.recv(4096).decode().strip(),
                             "/usr/local/bin:/usr/bin:/bin False")

    def test_fixed_opponent_pool_freezes_distinct_sources(self):
        root = Path(__file__).resolve().parents[3]
        spec = importlib.util.spec_from_file_location("arena", root / "scripts/run_codingame_arena.py")
        arena = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(arena)
        revision = json.loads((Path(__file__).parent / "exams.json").read_text())["ants"]["revision"]
        digests = set()
        for tier in ("strong", "stronger"):
            _, source, provenance = arena.fixed_opponent("ants", revision, tier)
            compile(source, "bot.py", "exec")
            self.assertEqual(provenance["sha256"], hashlib.sha256(source).hexdigest())
            digests.add(provenance["sha256"])
        self.assertEqual(len(digests), 2)
        with self.assertRaises(ValueError):
            arena.fixed_opponent("ants", "unexpected", "strong")

    def test_preparation_proof(self):
        root=Path(__file__).resolve().parents[3]
        spec=importlib.util.spec_from_file_location("arena",root/"scripts/run_codingame_arena.py")
        arena=importlib.util.module_from_spec(spec);spec.loader.exec_module(arena)
        with tempfile.TemporaryDirectory() as tmp:
            trial=Path(tmp);data=trial/"artifacts/data";data.mkdir(parents=True)
            bot=data/"frozen-bot.py";bot.write_text("pass")
            captured=trial/"artifacts/app/output/bot.py"
            captured.parent.mkdir(parents=True)
            captured.write_bytes(bot.read_bytes())
            meta=dict(condition="practice",exam="poker",revision="abc",status="frozen",submission_sha256=hashlib.sha256(bot.read_bytes()).hexdigest())
            (data/"summary.json").write_text(json.dumps(meta))
            (trial/"result.json").write_text(json.dumps({"verifier_result":{"rewards":{"submission_ready":1}}}))
            proof=data/"practice-receipts.json";proof.write_text("[]")
            with self.assertRaises(ValueError):arena.practice_provenance(bot,"poker","abc")
            proof.write_text(json.dumps([{"exam":"poker","views":11,"native_sha256":"a"*64}]))
            self.assertEqual(arena.practice_provenance(bot,"poker","abc")["completed_practice_matches"],1)
            with self.assertRaisesRegex(ValueError, "operator-side Harbor cutoff"):
                arena.practice_provenance(bot,"poker","abc",require_cutoff=True)
            proof = {"trial":trial.name,"reason":"agent_end","elapsed_s":12.0,"stopped_s":12.4,"budget_s":600}
            (trial/"codingame-cutoff.json").write_text(json.dumps(proof))
            self.assertEqual(arena.practice_provenance(bot,"poker","abc",require_cutoff=True)["cutoff"],proof)
            (trial/"codingame-cutoff.json").write_text(json.dumps({**proof,"budget_s":12.3}))
            with self.assertRaisesRegex(ValueError, "within its budget"):
                arena.practice_provenance(bot,"poker","abc",require_cutoff=True)

            captured.write_text("pass # different snapshot")
            with self.assertRaisesRegex(ValueError, "differs from the Harbor authoring snapshot"):
                arena.practice_provenance(bot,"poker","abc")
            captured.write_bytes(bot.read_bytes())
            bot.write_text("pass # changed")
            with self.assertRaises(ValueError):arena.practice_provenance(bot,"poker","abc")

    def test_expansion_solo_uses_native_success(self):
        for game in ("blockout", "minesweeper"):
            self.assertEqual(solo_reward(game, [1], 1, 40000), 1)
            self.assertEqual(solo_reward(game, [0], 0, 40000), 0)

    def test_solo(self):
        self.assertEqual(solo_reward('bender',[1],25,21),.84)
        self.assertEqual(solo_reward('bender',[1],15,21),1.)
        self.assertEqual(solo_reward('bender',[0],0,21),0.)
        self.assertEqual(solo_reward('selenia',[1],100,1000),.1)
