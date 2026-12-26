"""Run against pinned QuickJS, the vendored Java engine and the real grader."""
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / "benchmarks/conquest"))
from adapter import ROOT, LIMIT, digest, duel
from grader import grade, submission
from instance_schema import SEEDS, validate
from metric_rules import schedule, score, validate_clock
from event import play
from render import render
from practice import Practice
from replay import export, publish

TASK = BASE / "tasks/conquest/conquest-smoke-i01-standard/tests/instance.json"
LOW = (TASK.parents[1] / "solution/solve.sh").read_bytes().split(b"<<'BOT'\n")[1].split(b"\nBOT\n")[0] + b"\n"
HIGH = (ROOT / "practice_bot.js").read_bytes()
START = (ROOT / "kit/starter.js").read_bytes()


class Conquest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.compiled = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.compiled.cleanup)
        os.environ["CONQUEST_CLASSES"] = cls.compiled.name
        subprocess.run(["javac", "-encoding", "UTF-8", "-d", cls.compiled.name,
                        str(ROOT / "ReplayFrames.java"), *map(str, (ROOT / "native").rglob("*.java"))], check=True)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)
        self.bot = self.path / "bot.js"
        self.replay = self.path / "game.gz"
        self.practice = Practice(TASK, self.path)

    def test_seats_and_reproducibility(self):
        for bots, winner, rounds in [([LOW, HIGH], "PLR1", 32), ([HIGH, LOW], "PLR2", 42)]:
            result = duel(bots, SEEDS[0], self.replay)
            self.assertEqual((result["winner"], result["rounds"], result["faults"]), (winner, rounds, {}))
            self.assertEqual(result, duel(bots, SEEDS[0], self.replay))
            self.assertIn(b"CONTINUAL_1_1_A60_D70", gzip.decompress(self.replay.read_bytes()))

    def test_self_and_other(self):
        body = dict(source=LOW.decode(), seed=1234567, seat=2, opponent="self")
        same = self.practice.play(body)
        self.assertEqual(same["game"]["hashes"], [digest(LOW)] * 2)
        self.assertFalse(same["game"]["faults"])
        self.assertTrue(all(line.startswith("PLR2|") for line in same["transcript"]))
        custom = self.practice.play(dict(body, opponent="custom", other=HIGH.decode()))
        public = self.practice.play(dict(body, opponent="builtin"))
        self.assertEqual(custom["game"], public["game"])
        self.assertEqual(custom["game"]["hashes"], [digest(HIGH), digest(LOW)])
        for invalid in [dict(seed=-1), dict(seed=2147483648), dict(opponent="high"), dict(seat=True), dict(opponent="../other"), dict(path="bot.js")]:
            with self.assertRaises(ValueError):
                self.practice.play({**body, **invalid})
        self.practice.seal()
        with self.assertRaises(ValueError):
            self.practice.play(body)
        self.bot.write_bytes(START)
        output = self.path / "verifier"
        output.mkdir()
        result = grade(TASK, self.path / "final.json", self.bot, output)
        self.assertEqual(json.loads((output / "final.json").read_bytes())["metrics"], {"submission_present": 0})
        self.assertEqual(result["steps"], 0)
        self.assertFalse((output / "frozen-bot.js").exists())
        self.assertFalse((self.path / "replay.html").exists())

    def viewer(self):
        page = (self.path / "replay.html").read_text()
        self.assertNotIn("data:image/jpeg", page)
        self.assertNotIn("DeepSeek", page)
        self.assertNotIn("function onLine", page)
        data = page.split("const {games,edges,groups}=", 1)[1].split(";\n", 1)[0]
        return json.loads(data)

    def test_grade_replay(self):
        self.bot.write_bytes(LOW)
        evidence = self.path / "evidence.json"
        evidence.write_text(json.dumps(dict(protocol="conquest-bot/2.0", instance_sha256=digest(TASK.read_bytes()),
                                            practice_used=0)))
        score = grade(TASK, evidence, self.bot, self.path)
        self.assertNotIn("games", json.loads((self.path / "event.json").read_text()))
        self.assertEqual(score["steps"], 0)
        self.assertEqual(score["primary_metric"], "submission_present")
        self.assertEqual((self.path / "frozen-bot.js").read_bytes(), LOW)
        games = play(self.path, {"A": LOW, "B": HIGH}, SEEDS[:1])["games"]
        export(self.path, games)
        render(self.path, games[0])
        self.assertTrue((self.path / "replay.mp4").stat().st_size)
        view = self.viewer()
        self.assertEqual(len(view["edges"]), 82)
        self.assertEqual([g["bonus"] for g in view["groups"]], [5, 2, 5, 3, 7, 2])
        for game, replay in zip(games, view["games"], strict=True):
            for k in ("players", "seed", "rounds", "winner", "regions", "armies", "reason"):
                self.assertEqual(game[k], replay[k])
            board = replay["initial"]
            for turn, player, a, b, n, error, changes in replay["steps"]:
                if a and not error:
                    self.assertIn(sorted((a, b)), view["edges"])
                for j in range(0, len(changes), 3):
                    offset = 2 * (changes[j] - 1)
                    board[offset:offset+2] = changes[j+1:j+3]
            self.assertEqual(turn, game["rounds"])
            self.assertEqual([board[::2].count(i) for i in (1, 2)], game["regions"])
        previous = (self.path / "replay.html").read_bytes()
        with self.assertRaisesRegex(ValueError, "log hash"):
            export(self.path, [dict(games[0], replay_sha256="x")])
        self.assertEqual(previous, (self.path / "replay.html").read_bytes())

    def test_idle_and_forfeit_replay(self):
        games = []
        bad = b'function onLine(){throw "x"}'
        invalid = START.replace(b"'No moves'", b"""words[1]==='place_armies' ?
            player+' place_armies 1 0' : player+' attack/transfer 1 40 5'""")
        for i, pair in enumerate([[START, START], [bad, LOW], [bad, bad], [invalid, START]]):
            game = duel(pair, 101, self.path / f"game-{i:04d}.log.gz")
            games.append(dict(game, id=i, players=["bot-A", "bot-B"]))
        export(self.path, games)
        idle, failed, both, rejected = self.viewer()["games"]
        self.assertEqual((idle["winner"], idle["reason"]), ("NONE", "draw"))
        self.assertEqual([row[0] for row in idle["steps"]], list(range(1, 101)))
        self.assertEqual((failed["winner"], failed["reason"]), ("PLR2", "forfeit"))
        self.assertEqual((both["winner"], both["reason"]), ("NONE", "double_forfeit"))
        self.assertTrue(any(row[5] for row in rejected["steps"]))
        self.assertTrue(all(not row[6] for row in rejected["steps"]))
        with patch("replay.export", side_effect=RuntimeError("test failure")), patch("sys.stderr"):
            publish(self.path, games)
        self.assertIn("test failure", (self.path / "replay-error.txt").read_text())

    def test_forfeits(self):
        invalid = b'function onLine(s){if(s.startsWith("pick")) return "1 1 1 1 1 1"}'
        slow = b'function onLine(s){while(true){}}'
        g = duel([invalid, slow], 101, self.replay)
        self.assertEqual(g["reason"], "double_forfeit")
        self.assertEqual(g["faults"], {"PLR1": "invalid_pick", "PLR2": "budget"})
        g = duel([LOW, b'function onLine(s){throw "bad"}'], 101, self.replay)
        self.assertEqual((g["winner"], g["reason"]), ("PLR1", "forfeit"))
        g = duel([START, START], 101, self.replay)
        self.assertEqual((g["reason"], g["rounds"]), ("draw", 100))

    def test_bad_response_and_infrastructure(self):
        huge = b'function onLine(s){if(s.startsWith("pick"))return "0".repeat(100000)}'
        game = duel([huge, LOW], 202, self.replay)
        self.assertEqual(game["faults"], {"PLR1": "invalid_line"})
        with self.assertRaises(subprocess.TimeoutExpired):
            duel([LOW, HIGH], 101, self.path / "partial.gz", timeout=.001)
        self.assertFalse((self.path / "partial.gz").exists())

    def test_no_host_access(self):
        source = b"""if ([typeof process, typeof Date, typeof require, typeof Math.random,
          typeof fetch, typeof console].some(x => x !== 'undefined')) throw 'host';\n""" + LOW
        g = duel([source, HIGH], 101, self.replay)
        self.assertEqual(g["faults"], {})

    def test_submission(self):
        self.assertIsNone(submission(self.bot))
        self.assertIsNone(submission(self.path))
        for content in (b"", b"  ", b"\xff", b"a"*(LIMIT+1), START):
            self.bot.write_bytes(content)
            self.assertIsNone(submission(self.bot))
        self.bot.write_bytes(LOW)
        self.assertEqual(submission(self.bot), LOW)
        link = self.path / "link"
        link.symlink_to(self.bot)
        self.assertIsNone(submission(link))
        cfg = json.loads(TASK.read_bytes())
        with self.assertRaises(ValueError):
            validate(dict(cfg, official_seeds=[101]))

    def test_pair(self):
        plan = schedule(["A", "B"], SEEDS)
        self.assertEqual(len(plan), 10)
        for i, row in enumerate(plan):
            self.assertEqual(plan[i ^ 1]["players"], row["players"][::-1])
        for invalid in (["A"], ["A","B","C"], ["A","A"]):
            with self.assertRaises(ValueError):
                schedule(invalid, SEEDS)
        with self.assertRaises(ValueError):
            validate_clock(dict(trial="t", started=2, ended=1), 0)
        with self.assertRaises(ValueError):
            validate_clock(dict(trial="t", started=1, ended=2), -1)


if __name__ == "__main__":
    unittest.main()
