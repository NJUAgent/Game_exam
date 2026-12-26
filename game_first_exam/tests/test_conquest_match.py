"""Host-only match checks. Test fixtures never execute participant programs."""
import gzip
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from conquest_match import PROGRAM, TASKS, schedule, sha, stage, score, validate_collection, verify

TASK = TASKS / "conquest-championship-i01-standard"
SEEDS = json.loads((TASK / "tests/instance.json").read_bytes())["official_seeds"]


def save(p, obj):
    p.write_text(json.dumps(obj))


class Match(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.trials = {}
        self.image = "sha256:" + "a" * 64
        (self.base / "image.txt").write_text(self.image)
        self.run = self.enterContext(patch("conquest_match.validated_run",
            side_effect=lambda trial, task: (dict(trial=trial.name, started=1, ended=2), self.image)))
        for name in ("A", "B"):
            trial = self.base / ("trial-" + name)
            self.trials[name] = trial
            verifier = trial / "verifier"
            verifier.mkdir(parents=True)
            save(trial / "lock.json", dict(task=dict(name=TASK.name, digest=(TASK / "DIGEST").read_text().strip()),
                                          agent=dict(name="test", model_name=name), timeout_multiplier=1))
            save(trial / "result.json", dict(verifier_result=dict(rewards=dict(infra_error=0))))
            save(verifier / "metrics.json", dict(result_valid=True, infra_error=0, native_metrics=dict(submission_present=1)))
            bot = verifier / "frozen-bot.js"
            bot.write_text("// " + name)
            source = sha(bot)
            data = trial / "artifacts/data"
            data.mkdir(parents=True)
            (data / "practice.jsonl").touch()
            save(data / "practice-final.json", dict(protocol=PROGRAM, practice_used=0,
                                                    instance_sha256=sha(TASK / "tests/instance.json")))
            collected = trial / "artifacts/app/output"
            collected.mkdir(parents=True)
            (collected / "bot.js").write_bytes(bot.read_bytes())
            save(verifier / "event.json", dict(protocol=PROGRAM, family="championship", practice_used=0, development_s=1800,
                 status="complete" if source else "no_entry", source_sha256=source,
                 instance_sha256=sha(TASK / "tests/instance.json"), submission_present=1))
        self.entries = self.base / "entries"

    def test_collection_order(self):
        log = self.base / "trial.log"
        main, monitor, sim = [f"Collect hook in service '{name}' completed"
                              for name in ("main", "rcb_monitor", "sim")]
        stop = "Main service stopped"
        log.write_text("\n".join([main, stop, monitor, sim, "Verifier teardown warning"]))
        validate_collection(self.base)
        for lines in ([main, monitor, sim], [main, monitor, stop, sim], [main, stop, monitor],
                      [main, stop, sim], [main, "Failed to stop main service", monitor, sim]):
            with self.subTest(events=lines), self.assertRaisesRegex(ValueError, "incomplete Harbor"):
                log.write_text("\n".join(lines))
                validate_collection(self.base)

    def test_failed_kill_hook(self):
        with self.assertRaisesRegex(ValueError, "missing Harbor collection"):
            validate_collection(self.base)
        (self.base / "trial.log").write_text(
            "Collect hook in service 'main' failed ('kill -9 -1'): Command timed out after 30 seconds\n"
            "Main service stopped\nCollect hook in service 'rcb_monitor' completed\n"
            "Collect hook in service 'sim' completed\n")
        with self.assertRaisesRegex(ValueError, "incomplete Harbor"):
            validate_collection(self.base)

    def test_tampered_submission(self):
        (self.trials["A"] / "verifier/frozen-bot.js").write_text("replacement")
        with self.assertRaisesRegex(ValueError, "invalid frozen file"):
            stage(self.trials, self.entries, TASK)

    def test_repeated_trial(self):
        with self.assertRaisesRegex(ValueError, "duplicate trial"):
            stage({**self.trials, "A": self.trials["B"]}, self.entries, TASK)

    def test_changed_practice(self):
        (self.trials["A"] / "artifacts/data/practice.jsonl").write_text("{}\n")
        with self.assertRaisesRegex(ValueError, "practice"):
            stage(self.trials, self.entries, TASK)

    def test_mixed_images(self):
        self.run.side_effect = [(dict(trial=t.name, started=1, ended=2), "sha256:" + seat * 64)
                                for seat, t in self.trials.items()]
        with self.assertRaisesRegex(ValueError, "different verifier images"):
            stage(self.trials, self.entries, TASK)

    def test_different_budget(self):
        path = self.trials["A"] / "lock.json"
        save(path, {**json.loads(path.read_text()), "timeout_multiplier": 2})
        with self.assertRaisesRegex(ValueError, "budget"):
            stage(self.trials, self.entries, TASK)

    def test_three_entries(self):
        with self.assertRaisesRegex(ValueError, "two agents"):
            stage({**self.trials, "C": self.trials["A"]}, self.entries, TASK)

    def test_missing(self):
        trial = self.trials["B"] / "verifier"
        info = json.loads((trial / "event.json").read_bytes())
        save(trial / "event.json", dict(info, status="no_entry", source_sha256=None))
        save(trial / "metrics.json", dict(result_valid=True, infra_error=0,
                                          native_metrics=dict(submission_present=0)))
        stage(self.trials, self.entries, TASK)
        report = self.base / "report"
        report.mkdir()
        save(report / "report.json", dict(status="missing_submission", missing=["B"]))
        verify(self.base)
        self.assertFalse((self.entries / "B/frozen-bot.js").exists())

    def test_tiebreaks_and_forfeits(self):
        def terminal(regions, armies, winner, reason, faults=None):
            return dict(players=["A", "B"], raw_winner="NONE", regions=regions, armies=armies,
                        rounds=100, faults=faults or {}, reason=reason, winner=winner,
                        tournament_winner="NONE" if faults else winner)

        ordered = [terminal([19, 18], [42, 51], "PLR1", "regions"),
                   terminal([17, 17], [32, 34], "PLR2", "armies"),
                   terminal([10, 10], [22, 22], "NONE", "draw"),
                   terminal([3, 3], [6, 6], "NONE", "double_forfeit",
                            {"PLR1": "budget", "PLR2": "javascript"})]
        result = score(["A", "B"], ordered)
        self.assertIsNone(result["match_winner"])
        for row in result["scores"].values():
            self.assertEqual(row, dict(wins=1, losses=2, draws=1, forfeits=1, win_rate=0.25))
        single = terminal([3, 3], [6, 6], "PLR2", "forfeit", {"PLR1": "budget"})
        self.assertEqual(score(["A", "B"], [*ordered, single])["match_winner"], "B")
        with self.assertRaisesRegex(ValueError, "premature"):
            score(["A", "B"], [dict(ordered[2], rounds=99)])

    def test_both_missing(self):
        for trial in self.trials.values():
            verifier = trial / "verifier"
            info = json.loads((verifier / "event.json").read_bytes())
            save(verifier / "event.json", dict(info, status="no_entry", source_sha256=None))
            save(verifier / "metrics.json", dict(result_valid=True, infra_error=0,
                                                  native_metrics=dict(submission_present=0)))
        stage(self.trials, self.entries, TASK)
        report = self.base / "report"
        report.mkdir()
        save(report / "report.json", dict(status="missing_submission", missing=["A", "B"]))
        verify(self.base)
        save(report / "report.json", dict(status="complete", games=[], match_winner="B"))
        with self.assertRaisesRegex(ValueError, "unexpected result"):
            verify(self.base)

    def test_evidence(self):
        stage(self.trials, self.entries, TASK)
        report = self.base / "report"
        report.mkdir()
        hashes = {n:sha(self.entries/n/"frozen-bot.js") for n in self.trials}
        games = schedule(["A","B"], SEEDS)
        save(report/"schedule.json", dict(games=games, hashes=hashes))
        for game in games:
            stem = "game-%04d" % game["id"]
            log = report/(stem+".log.gz")
            log.write_bytes(gzip.compress((";"*9+str(game["seed"])+"\n---// GAME ENDED //---\nPLR2;0;0;35;104;26\n").encode()))
            game.update(hashes=[hashes[n] for n in game["players"]], winner="PLR2", raw_winner="PLR2",
                        tournament_winner="PLR2", reason="elimination", regions=[0,35], armies=[0,104],
                        rounds=26, faults={}, replay=log.name, replay_sha256=sha(log))
            save(report/(stem+".json"),game)
        result = dict(status="complete", games=games, **score(["A","B"],games))
        save(report/"report.json",result)
        verify(self.base)
        self.assertIsNone(result["match_winner"])
        self.assertEqual(result["scores"]["A"]["win_rate"], 0.5)
        (self.base / "image.txt").write_text("sha256:" + "b" * 64)
        with self.assertRaisesRegex(ValueError, "wrong verifier image"):
            verify(self.base)
        (self.base / "image.txt").write_text(self.image)
        games[0]["winner"]="PLR1"
        save(report/"game-0000.json",games[0])
        save(report/"report.json",result)
        with self.assertRaisesRegex(ValueError, "verdict"):
            verify(self.base)


if __name__ == "__main__":
    unittest.main()
