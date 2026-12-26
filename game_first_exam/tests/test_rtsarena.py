"""Native parity, information boundaries, competition and evidence checks."""

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

GAME = Path(__file__).resolve().parents[1]
ROOT = GAME / "benchmarks/rtsarena"
TASK = GAME / "tasks/rtsarena/rts-arena-duel-i01-standard"
sys.path.insert(0, str(GAME.parent / "scripts"))
sys.path.insert(0, str(ROOT))
import instance_schema
from adapter import TUNE, play, valid
from grader import grade
from metric_rules import PAIRS, SOLO, score
from practice import Practice
from render import render
from tournament import load
from rts_contest import verified_event

EMPTY = "export function decide(){return []}"


def rows(schedule):
    return [
        dict(
            seed=s,
            seat=p,
            bot=b,
            winner=p,
            end="destroyed",
            outcome="win",
            ticks=100,
            faults=[],
            hash=1,
            source="resim",
        )
        for s, p, b in schedule
    ]


class Rts(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.out = Path(temp.name)
        self.instance = TASK / "tests/instance.json"

    def viewer_data(self, folder):
        self.assertFalse((folder / "frames.json").exists())
        self.assertFalse((folder / "replay.mp4").exists())
        page = (folder / "replay.html").read_text()
        self.assertIn("WebGL", page)
        self.assertNotIn("__MATCH_DATA__", page)
        raw = page.split('<script id="match" type="application/json">', 1)[1]
        return json.loads(raw.split("</script>", 1)[0])

    def test_offline_viewer(self):
        sample = self.out
        msg = "</script><script>test()</script>"
        source = 'export function decide(){return [{cmd:"note",text:' + json.dumps(msg) + '},{cmd:"resign"}]}'
        row = play([source, EMPTY], paired=True, seat=2, seed=TUNE[0], bot=None, out=str(sample))
        render(sample, row)
        data = self.viewer_data(sample)
        self.assertEqual(data["labels"], ["Entry B", "Entry A"])
        self.assertEqual(data["commands"][0][2]["text"], msg)
        self.assertNotIn(msg, (sample / "replay.html").read_text())
        with self.assertRaises(ValueError):
            render(sample, dict(row, hash=row["hash"] + 1))

    def test_weights(self):
        data = rows(SOLO)
        for i in range(12):
            data[i].update(winner=3 - data[i]["seat"], outcome="loss")
            self.assertEqual(score(data)["weighted_win_rate"], (11 - i) / 12)
        self.assertEqual(score(rows(SOLO))["weighted_win_rate"], 1)
        for bad in (data[:-1], data + [data[0]], data[::-1]):
            with self.assertRaises(ValueError):
                score(bad)

    def test_contest_requires_complete_evidence(self):
        data = rows(SOLO)
        entries = [dict(trial="A", instance_sha256="instance", sha256="submission")]
        for i, row in enumerate(data, 1):
            folder = self.out / f"game-{i:02}"
            folder.mkdir()
            result = dict(tick=row["ticks"], hash=row["hash"], winnerTeam=row["winner"])
            (folder / "result.json").write_text(json.dumps(result))
            (folder / "log.jsonl").write_text("log")
            (folder / "replay.html").write_text("replay")
            row["artifacts"] = {
                path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                for path in folder.iterdir()
            }
            (folder / "match.json").write_text(json.dumps(dict(row, entries=entries)))
        event = dict(protocol="rts-arena-program/1.0", games=data, entries=entries, scores=score(data))
        (self.out / "event.json").write_text(json.dumps(event))
        self.assertEqual(verified_event(self.out, entries)["weighted_win_rate"], 1)
        with self.assertRaises(ValueError):
            verified_event(self.out, [dict(entries[0], trial="B")])
        for name in ("log.jsonl", "result.json", "replay.html", "match.json"):
            path = self.out / "game-01" / name
            original = path.read_bytes()
            path.write_text("{}")
            with self.subTest(name=name), self.assertRaises(ValueError):
                verified_event(self.out, entries)
            path.write_bytes(original)
        event["scores"]["weighted_win_rate"] = 0
        (self.out / "event.json").write_text(json.dumps(event))
        with self.assertRaises(ValueError):
            verified_event(self.out, entries)

    def test_pair(self):
        data = rows(PAIRS)
        self.assertEqual(len({(r["seed"], r["seat"]) for r in data}), 16)
        # Both games on each map have the same P1 winner, except three drawn maps.
        for i, r in enumerate(data):
            if i < 6:
                r.update(end="cutoff", outcome="cutoff", ticks=15000, winner=None)
            else:
                r.update(winner=1, outcome="win" if r["seat"] == 1 else "loss")
        self.assertEqual(
            score(data, True),
            dict(a_wins=5, b_wins=5, draws=6, double_faults=0, winner="tie"),
        )
        for bad in (data[:-1], data[::-1], data[:-1] + [data[-2]]):
            with self.assertRaises(ValueError):
                score(bad, True)
        for winner in (3, -1, 0, True, False, 1.0, 2.0, "1", "", [], {}, 1, 2):
            with self.subTest(winner=winner), self.assertRaises(ValueError):
                score([dict(data[0], winner=winner), *data[1:]], True)
        del data[0]["winner"]
        with self.assertRaises(ValueError):
            score(data, True)

    def test_winner_by_reason(self):
        for paired, schedule in ((False, SOLO), (True, PAIRS)):
            data = rows(schedule)
            for end, winner, outcome in (
                ("destroyed", 1, "win"),
                ("resign", 2 if paired else None, "loss"),
                ("mutual", None, "loss"),
                ("cutoff", None, "cutoff"),
            ):
                data[0].update(end=end, ticks=15000, winner=winner, outcome=outcome)
                score(data, paired)
                invalid = [3, -1, 0, True, False, 1.0, 2.0, "1"]
                invalid.extend([1, 2] if winner is None else [None])
                for value in invalid:
                    with (
                        self.subTest(paired=paired, end=end, value=value),
                        self.assertRaises(ValueError),
                    ):
                        score([dict(data[0], winner=value), *data[1:]], paired)
            for field, value in (("seat", True), ("seat", 1.0), ("outcome", "win")):
                with self.assertRaises(ValueError):
                    score([dict(data[0], **{field: value}), *data[1:]], paired)

    def test_tick_limit(self):
        for paired, schedule in ((False, SOLO), (True, PAIRS)):
            data = rows(schedule)
            data[0].update(end="cutoff", winner=None, outcome="cutoff", ticks=15000)
            score(data, paired)
            for ticks in (14999, 15001):
                with self.assertRaises(ValueError):
                    score([dict(data[0], ticks=ticks), *data[1:]], paired)
            data[0].update(end="destroyed", winner=1, outcome="win")
            score(data, paired)
            with self.assertRaises(ValueError):
                score([dict(data[0], winner=2), *data[1:]], paired)

    def test_paired_forfeits(self):
        fail = "export function decide(){throw Error()}"
        data = rows(PAIRS)
        for i, sources in enumerate(
            ([fail, EMPTY], [fail, EMPTY], [EMPTY, fail], [fail, fail])
        ):
            seed, seat, bot = PAIRS[i]
            dst = self.out / str(i)
            dst.mkdir()
            data[i] = play(
                sources, seed=seed, seat=seat, bot=bot, paired=True, out=str(dst)
            )
            self.assertEqual(data[i]["end"], "technical")
        self.assertEqual(
            score(data, True),
            dict(a_wins=13, b_wins=2, draws=0, double_faults=1, winner="A"),
        )
        for faults, winner in (
            ([1], 1),
            ([1], None),
            ([1], 2.0),
            ([2], True),
            ([False], 1),
            ([True], 2),
            ([1.0], 2),
            ([1, 1], 2),
            ([1, 2], 1),
            ([3], 2),
        ):
            with (
                self.subTest(faults=faults, winner=winner),
                self.assertRaises(ValueError),
            ):
                score([dict(data[0], faults=faults, winner=winner), *data[1:]], True)

    def test_submit_deadline(self):
        (self.out / "start.json").write_text(json.dumps(dict(utc=1000)))
        p = Practice(self.out, self.instance)
        with patch("practice.time.time", return_value=2799.999):
            p.run("submit", dict(request_id="before", source=EMPTY))
        self.assertEqual(p.entry["accepted"], 2799.999)
        for key, now in (("at", 2800), ("after", 2800.001)):
            with (
                patch("practice.time.time", return_value=now),
                self.assertRaisesRegex(ValueError, "closed"),
            ):
                p.run("submit", dict(request_id=key, source=EMPTY + " "))
        # A request arriving on time can cross the deadline during validation.
        with (
            patch("practice.time.time", side_effect=[2799.999, 2800]),
            self.assertRaisesRegex(ValueError, "closed"),
        ):
            p.run("submit", dict(request_id="late", source=EMPTY + " "))
        self.assertEqual(p.entry["source"], EMPTY)

    def test_seal(self):
        start = time.time()
        (self.out / "start.json").write_text(json.dumps(dict(utc=start)))
        p = Practice(self.out, self.instance)
        body = dict(request_id="one", source=EMPTY)
        sha = p.run("submit", body)["sha256"]
        self.assertEqual(p.run("submit", body)["sha256"], sha)
        with self.assertRaises(ValueError):
            p.run("submit", dict(body, source="bad"))
        with self.assertRaises(ValueError):
            p.run("submit", dict(request_id="two", source="bad"))
        with self.assertRaises(ValueError):
            p.run(
                "practice",
                dict(
                    request_id="three",
                    source=EMPTY,
                    seed=SOLO[0][0],
                    bot="idle",
                    limit=1,
                    seat=1,
                    paired=False,
                ),
            )
        (self.out / "end.json").write_text(
            json.dumps(dict(trial="mock", started=start, ended=time.time()))
        )
        p.seal()
        path = self.out / "entry.json"
        entry = load(path)
        self.assertEqual(entry["sha256"], sha)
        clock = dict(entry["clock"], started=1000, ended=2801)
        for accepted in (999.999, 2800, 2800.001, True, None, "1001"):
            path.write_text(json.dumps(dict(entry, clock=clock, accepted=accepted)))
            with self.subTest(accepted=accepted), self.assertRaises(ValueError):
                load(path)
        path.write_text(json.dumps(dict(entry, clock=clock, accepted=2799.999)))
        self.assertEqual(load(path)["sha256"], sha)
        with self.assertRaises(ValueError):
            p.run("submit", dict(body, request_id="four"))
        path.write_text(json.dumps(dict(entry, source=EMPTY + " ")))
        with self.assertRaises(ValueError):
            load(path)
        path.write_text(json.dumps(dict(entry, source="", sha256=None)))
        self.assertEqual(grade(path, self.instance, self.out)["status"], "NO_ENTRY")

    def test_sandbox(self):
        for source in [
            "while(true){}",
            "import x from 'fs';" + EMPTY,
            "export const f=1",
            "x" * 262145,
        ]:
            self.assertFalse(valid(source))
        for body in [
            "while(true){}",
            "return process.env",
            "return [Date.now()]",
            "return [Math.random()]",
            "return {}",
        ]:
            r = play(
                ["export function decide(){" + body + "}"],
                seed=TUNE[0],
                seat=1,
                bot="idle",
                limit=21,
            )
            self.assertEqual(r["faults"], [1])
        r = play(
            ["export function decide(){throw Error()}"] * 2,
            seed=TUNE[0],
            seat=1,
            bot=None,
            paired=True,
            out=str(self.out),
        )
        self.assertEqual(r["faults"], [1, 2])

    def test_fog(self):
        source = """export function decide(o){
          return [55,99999].map(id=>({cmd:'train',building_id:id,unit_type:'worker'}))
            .concat([{cmd:'build',near:55,building_type:'house'}, {cmd:'move',units:'army',to:55}])
        }"""
        r = play([source], seed=TUNE[0], seat=1, bot="idle", limit=21)
        self.assertEqual(
            r["trace"][0]["feedback"], [dict(ok=False, error="invalid")] * 4
        )
        self.assertEqual(r["trace"][0]["obs"]["enemy_units"], [])
        self.assertNotIn("seed", r["final"])
        self.assertNotIn(
            "board", json.loads((ROOT / "practice.json").read_text())["seeds"]
        )

    def test_native_null(self):
        r = play([EMPTY], seed=489649, seat=1, bot="rush", out=str(self.out))
        self.assertEqual(
            (r["ticks"], r["hash"], r["source"]), (7600, 3441442023, "resim")
        )

    def test_native_order(self):
        s = """export function decide(o) {
          return o.t===0?[{cmd:'train',building_id:53,unit_type:'worker',count:1}]:[]
        }"""
        r = play([s], seed=489649, seat=1, bot="rush", out=str(self.out))
        self.assertEqual((r["ticks"], r["hash"]), (7610, 4061663930))

    def test_terminal_batch(self):
        # Resignation ends a match before step(), including on a checkpoint.
        for paired in (False, True):
            for seat, sec in ((1, 0), (2, 2), (1, 10), (2, 12)):
                with self.subTest(paired=paired, seat=seat, sec=sec):
                    dst = self.out / f"{paired}-{sec}"
                    dst.mkdir()
                    src = """export function decide(o) {
                      return o.t === TIME ? [{cmd:"resign"}] : []
                    }""".replace("TIME", str(sec))
                    match = play(
                        [src, EMPTY] if paired else [src],
                        paired=paired,
                        seat=seat,
                        seed=TUNE[0],
                        bot=None if paired else "idle",
                        out=str(dst),
                    )
                    self.assertEqual(match["source"], "resim")
                    self.assertEqual(match["end"], "resign")
                    self.assertEqual(match["ticks"], sec * 10)
                    self.assertEqual(match["winner"], 3 - seat if paired else None)
                    render(dst, match)
                    payload = self.viewer_data(dst)
                    self.assertEqual(payload["result"]["tick"], sec * 10)
                    self.assertEqual(payload["result"]["hash"], match["hash"])
                    self.assertEqual(payload["commands"][-1][2]["cmd"], "resign")
                    log = map(json.loads, (dst / "log.jsonl").read_text().splitlines())
                    checkpoints = [r["t"] for r in log if r["type"] == "state"]
                    self.assertEqual(checkpoints, list(range(100, sec * 10 + 1, 100)))

    def test_post_terminal_commands(self):
        src = """export function decide() {
          return [{cmd:"resign"}, {cmd:"note",text:"late"}, {cmd:"resign"}]
        }"""
        row = play(
            [src, EMPTY], seed=TUNE[0], seat=1, paired=True, bot=None, out=str(self.out)
        )
        self.assertEqual((row["ticks"], row["winner"], row["end"]), (0, 2, "resign"))
        log = map(json.loads, (self.out / "log.jsonl").read_text().splitlines())
        commands = [r for r in log if r["type"] == "cmd"]
        self.assertEqual(
            [c.get("err") for c in commands], [None, "game_over", "game_over"]
        )

    def test_replay_init_failure(self):
        # Break only the independent replay constructor in a private copy.
        tmp = shutil.copytree(ROOT, self.out / "fault")
        replay = tmp / "native/tools/lib/replay.mjs"
        original = "return newGameOf(rep.sim, rep.start);"
        code = replay.read_text()
        self.assertEqual(code.count(original), 1)
        replay.write_text(code.replace(original, 'throw Error("replay init failed");'))
        src = 'export function decide(){return [{cmd:"resign"}]}'
        proc = subprocess.run(
            ["node", "engine.mjs"],
            cwd=tmp,
            check=False,
            input=json.dumps(
                dict(
                    sources=[src],
                    python=sys.executable,
                    seed=TUNE[0],
                    seat=1,
                    bot="idle",
                    out=str(self.out),
                )
            ),
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertTrue((self.out / "result.json").exists())
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("Error: replay init failed", proc.stderr)
        self.assertEqual(proc.stdout, "")

    def test_resignation_score(self):
        for paired, schedule in ((False, SOLO), (True, PAIRS)):
            games = rows(schedule)
            games[0].update(
                ticks=0,
                end="resign",
                outcome="loss",
                winner=3 - games[0]["seat"] if paired else None,
            )
            result = score(games, paired)
            if paired:
                self.assertEqual(result["b_wins"], 1)
            else:
                self.assertEqual(result["weighted_win_rate"], 11 / 12)
            games[1]["ticks"] = 0
            with self.assertRaises(ValueError):
                score(games, paired)

    def test_public_example_and_partial_queue(self):
        text = (TASK / "instruction.md").read_text()
        src = text.split("```js\n")[1].split("```")[0]
        self.assertIn("/app/manual.md", text)
        manual = (ROOT / "kit/manual.md").read_text()
        catalog = json.loads((ROOT / "kit/catalog.json").read_text())
        for tech in catalog["techs"]:
            self.assertIn(f"`{tech}`", manual)
        self.assertEqual(
            {p.name for p in (ROOT / "kit").iterdir() if p.is_file()},
            {"tools.json", "catalog.json", "manual.md", "game_client.py"},
        )
        for count, queued in ((1, 1), (10, 5)):
            r = play(
                [src.replace("count:1", f"count:{count}")],
                seed=TUNE[0],
                seat=1,
                bot="idle",
                limit=140,
            )
            self.assertEqual(r["faults"], [])
            first, second = r["trace"][:2]
            self.assertEqual(first["feedback"], [{"ok": True}])
            self.assertEqual(first["obs"]["workers"]["n"], 6)
            self.assertEqual(second["obs"]["pop"]["used"], 7 + queued)
            tc = next(
                b for b in second["obs"]["buildings"] if b["type"] == "town_center"
            )
            self.assertEqual(tc["queue"], [f"workerx{queued}"])
            self.assertEqual(tc["next_in"], 10)
            self.assertEqual(r["final"]["workers"]["n"], 7)

    def test_rejected_order_and_standing_order(self):
        src = """export function decide(o, f) {
          if (o.t === 0) return [{cmd:"advance_tier"}, {cmd:"auto_train",unit_type:"worker"},
                                {cmd:"attack_move",units:"army",target:"enemy_base"}]
          if (o.t === 2) return [{cmd:"note",text:"errors="+f.map(x=>x.error||"ok").join(",")}]
          return []
        }"""
        r = play([src], seed=TUNE[0], seat=2, bot="idle", limit=41)
        self.assertEqual(r["final"]["note"], "errors=insufficient_resources,ok,invalid")
        self.assertEqual(len(r["trace"][1]["obs"]["results"]), 2)
        self.assertEqual(r["final"]["standing_orders"][0]["queued_since_set"], 2)

    def test_schema(self):
        cfg = json.loads(self.instance.read_text())
        instance_schema.validate(cfg)
        for k, v in [
            ("score_weights", [0, 1]),
            ("l0_games", 3),
            ("program_protocol", "wrong"),
        ]:
            with self.assertRaises(ValueError):
                instance_schema.validate(dict(cfg, **{k: v}))
        self.assertEqual(set(TUNE).intersection(s for s, _, _ in SOLO), set())

    def test_paired_practice(self):
        r = play([EMPTY], seed=489649, seat=2, bot="boom", limit=41, paired=True)
        self.assertEqual([t["tick"] for t in r["trace"]], [0, 20, 40])
        self.assertEqual(r["final"]["you"], 2)


if __name__ == "__main__":
    unittest.main()
