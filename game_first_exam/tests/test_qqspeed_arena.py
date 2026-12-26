"""Four-player tests. CPU-only by default, GPU integration via --gpu. No API calls."""

from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

GAME = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GAME / "benchmarks/qqspeed_arena"))
from arena_core import check, config, digest, mask, standings, MAPS, MODES, PROTOCOL
from check_seal import verify as verify_seal
from match import engine_hash, race, read, save, verify
from prepare import prepare, digest as task_digest

GPU = "--gpu" in sys.argv
if GPU:
    sys.argv.remove("--gpu")


def bundle(seq, source=None):
    item = {
        "manifest.json": {"mode": "driver" if source else "actions", "version": 1},
        "actions.json": seq,
    }
    if source:
        item["driver.js"] = source
    return item


def roster(path, family, mode):
    entries = []
    for i, label in enumerate("ABCD"):
        profile = config(family, mode, i)
        seq = [1 + 64 * (k % 17 == i) + 256 * (k % 101 == i and mode == "item") for k in range(18181)]
        code = None
        if i in (0, 2):
            code = """function act(s,p,a) {
              if (s.tick<2000 && !s.rgb) return "view";
              if (s.tick<2000 && s.rgb.length !== 388800) return -1;
              return a.slice(s.tick, s.tick+512)
            }"""
        if i == 1 and family == "egypt" and mode == "item":
            code = "function act(s){return s.tick ? -9 : 1}"
        raw = dict(version=1, task=digest(profile), bundle=bundle(seq, code))
        save(path / f"{i}.json", raw)
        entries.append(dict(profile=profile, label=label, version=1, sha256=digest(raw)))
    save(
        path / "roster.json",
        dict(protocol=PROTOCOL, family=family, mode=mode, engine=engine_hash(), entries=entries),
    )


class Grid(unittest.TestCase):
    def test_round_freeze_and_rotation(self):
        from rotation import prepare_rounds, check_rounds
        from finish import run_series

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = root / "roster"
            base.mkdir()
            roster(base, "city", "item")
            rounds = root / "rounds"
            prepare_rounds(base, rounds)
            frozen = check_rounds(base, rounds)
            self.assertEqual(frozen["grids"], [list(x) for x in ("ABCD", "BCDA", "CDAB", "DABC")])
            for n in range(4):
                for seat, label in enumerate(frozen["grids"][n]):
                    idx = "ABCD".index(label)
                    a = read(base / f"{idx}.json")
                    b = read(rounds / str(n + 1) / "roster" / f"{seat}.json")
                    self.assertEqual(digest(b["bundle"]), frozen["participants"][idx]["policy"])
                    self.assertEqual(b["bundle"], a["bundle"])
            with self.assertRaises(FileExistsError):
                run_series(root)
            # Even a re-signed local seat must still match the original frozen entry.
            folder = rounds / "3/roster"
            raw = read(folder / "0.json")
            raw["bundle"]["params.json"] = {"changed": True}
            save(folder / "0.json", raw)
            meta = read(folder / "roster.json")
            meta["entries"][0]["sha256"] = digest(raw)
            save(folder / "roster.json", meta)
            with self.assertRaises(ValueError):
                check_rounds(base, rounds)

    def test_unstarted_rounds_only(self):
        from unittest.mock import patch
        from finish import run_remaining
        from rotation import prepare_rounds
        from preflight import check_grid

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            base, rounds = root / "roster", root / "rounds"
            base.mkdir()
            roster(base, "city", "item")
            prepare_rounds(base, rounds)
            first = rounds / "1"
            (first / "match").mkdir()
            with patch("preflight.Arena", side_effect=RuntimeError("GPU")):
                with self.assertRaisesRegex(RuntimeError, "GPU"):
                    check_grid(first / "roster")
            with patch("finish.subprocess.run") as launch, patch("finish.verify") as verify:
                run_remaining(root)
                self.assertEqual(launch.call_count, 4)
                launch.reset_mock()
                (first / "roster/official-started").mkdir()
                with self.assertRaises(ValueError):
                    run_remaining(root)
                launch.assert_not_called()
                (first / "match/started").touch()
                run_remaining(root)
                verify.assert_called_once_with(first / "match", first / "roster", native=True)
                self.assertEqual(
                    [Path(c.args[0][-1]).parent.name for c in launch.call_args_list], ["2", "3", "4"]
                )
                launch.reset_mock()
                (rounds / "4/roster/official-started").mkdir()
                (rounds / "4/match").mkdir()
                (rounds / "4/match/started").touch()
                with self.assertRaises(ValueError):
                    run_remaining(root)
                launch.assert_not_called()

    def test_series_ties_missing_and_priority(self):
        from rotation import rank_series, FORMAT

        names = list("ABCD")
        grids = [names[n:] + names[:n] for n in range(4)]
        plan = dict(protocol=FORMAT, participants=[dict(name=k, policy=k) for k in names], grids=grids)

        def dnf(i, k, p):
            return dict(
                slot=i, name=k, place=1, finished=False, end_reason="timeout", progress=p, score=40 * p
            )

        finals = [
            dict(results=[dnf(i, k, 0.9 if k == "B" else 0) for i, k in enumerate(grid)]) for grid in grids
        ]
        finals[0]["results"][0] = dict(
            slot=0, name="A", place=1, finished=True, end_reason="finished", finish_tick=18000, score=90
        )
        rows = rank_series(plan, finals)
        self.assertEqual([(r["name"], r["rank"]) for r in rows], [("A", 1), ("B", 2), ("C", 3), ("D", 3)])
        self.assertEqual(rows[1]["points"], 144)
        with self.assertRaises(ValueError):
            rank_series(plan, finals[:3])
        with self.assertRaises(ValueError):
            rank_series(plan, [finals[0]] * 4)
        finals[0]["results"][0]["score"] = 10
        with self.assertRaises(ValueError):
            rank_series(plan, finals)

    def test_series_native_and_replay(self):
        if not GPU:
            self.skipTest("needs NVIDIA Vulkan and pinned upstream")
        from rotation import prepare_rounds, verify_series
        from viewer import export
        from series_report import publish

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            base = root / "roster"
            base.mkdir()
            roster(base, "city", "speed")
            rounds = root / "rounds"
            prepare_rounds(base, rounds)
            for n in range(1, 5):
                folder = rounds / str(n)
                (folder / "roster/official-started").mkdir()
                race(folder / "roster", folder / "match")
                dest = root / f"round-{n}"
                import shutil

                shutil.copytree(folder / "match", dest)
                export(dest)
            series = verify_series(base, rounds)
            publish(root, series)
            self.assertEqual(len(series["standings"]), 4)
            self.assertEqual(len(series["records"]), 4)
            self.assertIn("round-4/index.html", (root / "index.html").read_text())
            with self.assertRaises(FileExistsError):
                prepare_rounds(base, rounds)
            (rounds / "2/match/started").unlink()
            with self.assertRaises(ValueError):
                verify_series(base, rounds, native=False)

    def test_practice_can_be_started_only_once(self):
        from train import train
        from unittest.mock import patch

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            prepare(GAME / "tasks/qqspeed", root / "plan", "city", "item")
            with patch("train.subprocess.run") as run:
                run.return_value.returncode = 0
                train(root / "plan", root / "jobs", "harbor")
                self.assertEqual(run.call_count, 4)
                with self.assertRaises(FileExistsError):
                    train(root / "plan", root / "different-jobs", "harbor")
                self.assertEqual(run.call_count, 4)

    def test_masks(self):
        self.assertEqual(check(bundle([0, 511]), "item"), "actions")
        self.assertEqual(check(bundle([255]), "speed"), "actions")
        for value in (None, True, 0.5, -1, 512, "1"):
            with self.assertRaises(ValueError):
                mask(value, "item")
        with self.assertRaises(ValueError):
            check(bundle([256]), "speed")
        with self.assertRaises(ValueError):
            config("city", "item", True)
        with self.assertRaises(ValueError):
            check(bundle([1] * 18182), "item")

    def test_ties_and_failure(self):
        frame = [
            10000,
            [[[True, 121, 200]], [[True, 121, 200]], [[False, 0, 175]], [[False, 0, 190]]],
            [0, 1, 3, 2],
            121,
            True,
        ]
        rows = standings(frame, 100, ["finished", "finishTime", "progress"], {3: "driver_error"})
        self.assertEqual([r["place"] for r in rows], [1, 1, 3, 4])
        self.assertEqual(rows[0]["score"], rows[1]["score"])
        self.assertGreater(rows[1]["score"], rows[2]["score"])
        self.assertEqual([r["score"] for r in rows[2:]], [35, 0])

    def test_seal(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            profile = config("city", "item", 2)
            meta = dict(profile=profile, renderer=None, receipt=None)
            save(root / "final.json", meta)
            self.assertFalse(verify_seal(root, profile))
            raw = dict(version=2, task=digest(profile), bundle=bundle([1, 5, 9]))
            meta["receipt"] = dict(version=2, sha256=digest(raw))
            save(root / "final.json", meta)
            for fname in ("accepted.json", "sealed.json"):
                save(root / fname, raw)
            self.assertTrue(verify_seal(root, profile))
            with self.assertRaises(ValueError):
                verify_seal(root, config("city", "item", 3))
            raw["bundle"]["actions.json"][0] = 5
            save(root / "sealed.json", raw)
            with self.assertRaises(ValueError):
                verify_seal(root, profile)

    def test_qualification_tasks(self):
        with TemporaryDirectory() as tmp:
            for family in MAPS:
                for mode in MODES:
                    out = Path(tmp) / (family + mode)
                    prepare(GAME / "tasks/qqspeed", out, family, mode, 1)
                    plan = read(out / "grid.json")
                    self.assertEqual([e["label"] for e in plan], ["low", "high", "max", "none"])
                    for i, e in enumerate(plan):
                        task = out / e["task"]
                        self.assertEqual(task_digest(task), e["digest"])
                        self.assertEqual(e["profile"], config(family, mode, i))
                        text = (task / "instruction.md").read_text()
                        self.assertNotIn("1–6", text)
                        self.assertIn("one development session", text)
                        self.assertIn("same frozen submission", text)
                        self.assertIn("sum of the four race scores", text)
                        self.assertNotIn("the five AI", text)
                        self.assertNotIn("the official race starts", text.lower())
                        self.assertIn("three native ai", text.lower())
                        self.assertEqual("swap the two" in text, mode == "item")
                        self.assertFalse((task / "solution").exists())
                        self.assertIn("qualify.py", (task / "environment/docker-compose.yaml").read_text())
                        cfg = read(out / (e["label"] + ".json"))
                        self.assertEqual(cfg["agents"][0]["kwargs"]["reasoning_effort"], e["label"])
                        self.assertEqual(cfg["n_samples"], 1)
                        self.assertEqual(cfg["environment"]["import_path"], "game_docker:GameDockerEnvironment")
                        self.assertTrue(cfg["agents"][0]["kwargs"]["skip_install"])
                        self.assertIn("Work offline", text)
                        self.assertIn("check_seal.py", (task / "tests/test.sh").read_text())
                        self.assertEqual(cfg["retry"]["max_retries"], 0)

    @unittest.skipUnless(GPU, "needs NVIDIA Vulkan and pinned upstream")
    def test_race(self):
        for family in MAPS:
            for mode in MODES:
                with self.subTest(family=family, mode=mode), TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    out = root / "match"
                    roster(root, family, mode)
                    race(root, out)
                    f = verify(out, root, native=True)
                    self.assertEqual(f["views"], [4, 0, 4, 0])
                    self.assertEqual(len(f["results"]), 4)
                    events = read(out / "events.json")
                    self.assertEqual(any(e[2] == "use" for e in events), mode == "item")
                    if (family, mode) == ("egypt", "item"):
                        self.assertEqual(f["failures"], {"1": [1, "driver_error"]})
                        self.assertEqual(f["results"][1]["score"], 0)
                    else:
                        self.assertFalse(f["failures"])
                    self.assertTrue(any(r["finished"] for r in f["results"]))
                    with self.assertRaises(FileExistsError):
                        race(root, out)
                    f["results"][0]["score"] += 1
                    save(out / "final.json", f)
                    with self.assertRaises(ValueError):
                        verify(out, root)


if __name__ == "__main__":
    unittest.main(verbosity=2)
