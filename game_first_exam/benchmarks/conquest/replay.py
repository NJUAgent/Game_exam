"""Offline replay derived solely from verified Conquest logs, never from bot source."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
SEATS = ("neutral", "PLR1", "PLR2")
REASONS = ("elimination", "regions", "armies", "draw", "forfeit", "double_forfeit")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def topology(lines):
    def pairs(key):
        prefix = f"PLR1|-->|setup_map {key} "
        row, = [line[len(prefix):] for line in lines if line.startswith(prefix)]
        require(prefix.replace("PLR1", "PLR2") + row in lines, "different seat maps")
        fields = row.split()
        return zip(fields[::2], fields[1::2], strict=True)

    regions = {int(k): int(v) for k, v in pairs("regions")}
    groups = [{"ids": sorted(i for i, group in regions.items() if group == int(k)), "bonus": int(bonus)}
              for k, bonus in pairs("super_regions")]
    edges = [sorted([int(k), int(v)]) for k, values in pairs("neighbors") for v in values.split(",")]
    require([g["ids"] for g in groups] == [list(range(a, b + 1)) for a, b in
            [(1, 9), (10, 13), (14, 20), (21, 26), (27, 38), (39, 42)]], "unsupported region layout")
    require(len(edges) == len(set(map(tuple, edges))) == 82
            and all(1 <= a < b <= 42 for a, b in edges), "invalid connections")
    return {"edges": edges, "groups": groups}


def check_board(board, update):
    fields = update.split()[1:]
    actual = [value for i in range(42) for value in (str(i + 1), SEATS[board[i*2]], str(board[i*2+1]))]
    require(actual == fields, "replay disagrees with map update")


def frames(game, raw, edges, scratch):
    """Store one initial board, then only the changed region triples after each action."""
    log, output = scratch / "match.log", scratch / "snapshots"
    log.write_bytes(raw)
    subprocess.run(["java", "-Xmx128m", "-Djava.awt.headless=true", "-cp",
                    os.environ.get("CONQUEST_CLASSES", str(ROOT / "classes")),
                    "conquest.engine.ReplayFrames", str(log), str(output)],
                   check=True, timeout=30, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    updates = [s for s in raw.decode().splitlines() if s.startswith("PLR1|-->|update_map ")]
    require(len(updates) == game["rounds"] + 1, "incomplete round log")
    expected = [game["raw_winner"], game["regions"][0], game["armies"][0],
                game["regions"][1], game["armies"][1], game["rounds"]]
    state, steps, turn, empty = None, [], 1, True
    with output.open() as stream:
        require(next(stream).strip().split(";") == list(map(str, expected)), "native result mismatch")
        for line in stream:
            if line.strip() == "-":
                check_board(state, updates[turn])
                if empty:
                    steps.append([turn, 0, 0, 0, 0, "", []])
                turn += 1
                empty = True
                continue
            fields, error = line.rstrip().split("|", 1)
            player, src, dst, n, *board = map(int, fields.split())
            require(len(board) == 84, "incomplete board")
            if state is None:
                check_board(board, updates[0])
                initial = state = board
                continue
            require(player in (1, 2) and 1 <= dst <= 42 and 0 <= src <= 42, "invalid order")
            require(error or not src or sorted([src, dst]) in edges, "non-adjacent action")
            delta = []
            for i in range(0, 84, 2):
                if board[i:i+2] != state[i:i+2]:
                    region = i // 2 + 1
                    require(not error and region in (src, dst), "unexpected board change")
                    delta.extend([region, board[i], board[i+1]])
            steps.append([turn, player, src, dst, n, error, delta])
            state, empty = board, False
    require(turn == len(updates) and empty and steps, "incomplete replay")
    return initial, steps


def export(out, games, target=None):
    """Write a self-contained viewer atomically. No logs, names or source paths are fetched by JS."""
    target = target or out / "replay.html"
    require(target.suffix == ".html", "expected HTML output")
    template = (ROOT / "replay.html.in").read_text()
    before, after = template.split("@@PAYLOAD@@")
    layout = None
    with tempfile.TemporaryDirectory(dir=target.parent) as staging, tempfile.TemporaryDirectory() as temp:
        dest = Path(staging) / "replay.html"
        with dest.open("w", encoding="utf-8") as html:
            for i, game in enumerate(games):
                log = f"game-{i:04d}.log.gz"
                require(game["id"] == i and game["replay"] == log, "incorrect game order")
                require(len(game["players"]) == 2 and all(re.fullmatch(r"[A-Za-z0-9_-]{1,64}", name)
                        for name in game["players"]), "invalid player ID")
                require(game["reason"] in REASONS and game["winner"] in ("PLR1", "PLR2", "NONE")
                        and type(game["seed"]) is int, "invalid game metadata")
                packed = (out / log).read_bytes()
                require(hashlib.sha256(packed).hexdigest() == game["replay_sha256"], "log hash mismatch")
                raw = gzip.decompress(packed)
                lines = raw.decode().splitlines()
                require(lines[0].split(";")[9] == str(game["seed"]), "wrong seed")
                current = topology(lines)
                if layout is None:
                    layout = current
                    html.write(before + json.dumps(layout)[:-1] + ',"games":[')
                else:
                    require(current == layout, "topology changed")
                    html.write(",")
                initial, steps = frames(game, raw, layout["edges"], Path(temp))
                row = {key: game[key] for key in ("id", "players", "seed", "rounds", "winner",
                                                  "reason", "raw_winner", "regions", "armies")}
                payload = json.dumps(dict(row, initial=initial, steps=steps), separators=(",", ":"))
                html.write(payload.replace("<", r"\u003c"))
            require(layout, "no completed games")
            html.write("]}" + after)
        dest.replace(target)
    return target


def publish(out, games):
    """An optional artifact failure must not turn a valid score into an infrastructure error."""
    try:
        export(out, games)
    except Exception as exc:
        message = f"Conquest replay unavailable: {type(exc).__name__}: {exc}"
        print(message, file=sys.stderr)
        try:
            (out / "replay-error.txt").write_text(message + "\n")
        except OSError:
            pass


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="completed verifier/ or match report/ directory")
    parser.add_argument("--output", type=Path, help="optional standalone .html destination")
    args = parser.parse_args()
    records, = [args.directory / f for f in ("event.json", "report.json") if (args.directory / f).is_file()]
    result = json.loads(records.read_bytes())
    if result["status"] != "complete" or not result.get("games"):
        parser.error("no completed games to replay")
    print(export(args.directory, result["games"], args.output))
