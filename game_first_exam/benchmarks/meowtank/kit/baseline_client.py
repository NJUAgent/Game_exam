"""Play a local candidate against the isolated opponent."""
from http.client import HTTPConnection, HTTPException
import json
import os
from pathlib import Path
import sys

from baseline_protocol import IO_TIMEOUT, PORT, REPLAY_LIMIT, encode, read_body

KIT = Path("/app/kit")
sys.path.insert(0, str(KIT))
import arena
import core
import engine


def play(command, seed, style, seat):
    bot = None
    # Harbor grants access to the simulator by HTTP host name, not by container IP.
    host = os.environ.get("TANK_BASELINE_HOST", "sim")
    connection = HTTPConnection(host, PORT, timeout=IO_TIMEOUT)
    path, request = "/practice", {"seed": seed, "style": style, "seat": seat}
    try:
        while True:
            connection.request("POST", path, encode(request), {"Content-Type": "application/json"})
            with connection.getresponse() as response:
                if response.status != 200:
                    raise ValueError(f"practice service returned HTTP {response.status}")
                message = read_body(response, response.headers, REPLAY_LIMIT)
            if set(message) == {"replay"}:
                replay = message["replay"]
                if bot:
                    replay["stderr"][seat] = bot.stderr
                    replay["stderr_dropped"][seat] = bot.stderr_dropped
                    replay["result"]["bots"][seat]["stderr_tail"] = bot.report()["stderr_tail"]
                    for index, usage in enumerate(bot.used):
                        replay["used_ms"][index][seat] = usage
                return replay
            if set(message) != {"turn", "state"} or seat is None or connection.sock is None:
                raise ValueError("practice service did not return a game")
            turn = message["turn"]
            if bot is None:
                bot = core.Bot([command], (2000, 50), (4000, 2000))
            line = bot.receive(bot.send(message["state"], turn), turn)
            path = "/orders"
            if line is None:
                request = {"fault": bot.faults[-1]["kind"]}
            else:
                bot.ok()
                request = {"orders": line.rstrip("\r\n")}
    except HTTPException as exc:
        raise ValueError("invalid practice response") from exc
    finally:
        connection.close()
        if bot is not None:
            bot.close()


def run(args, left, right):
    local = right if left is None else left
    seat = None if local is None else (1 if left is None else 0)
    command = None
    if local is not None:
        command = arena.build(arena.Entry(local), "exe")

    if args.command == "play":
        replay = play(command, args.seed, args.style, seat)
        path = core.save_replay(replay, arena.REPLAYS / (args.out + ".json"))
        page = arena.write_html(engine.expand(replay), path.with_suffix(".html"))
        r = replay["result"]
        winner = "draw" if r["winner"] < 0 else replay["names"][r["winner"]]
        print(f"Seed {args.seed} · {args.style} · {winner} · {r['reason']} · {r['turns']} turns")
        print(f"Replay: {path}\nHTML: {page}")
        return 0

    points = [0.0, 0.0]
    wins = [0, 0]
    draws = 0
    for index in range(args.games):
        swap = index % 2
        player_seat = None if seat is None else seat ^ swap
        replay = play(command, args.seed + index // 2, args.style, player_seat)
        result = replay["result"]
        for entry in (0, 1):
            points[entry] += result["score"][entry ^ swap]
        if result["winner"] < 0:
            draws += 1
        else:
            wins[result["winner"] ^ swap] += 1
    labels = ["baseline" if path is None else Path(path).stem for path in (left, right)]
    print(f"{args.games} games · seeds {args.seed}–{args.seed + (args.games - 1) // 2} · {args.style}")
    print(f"{labels[0]} vs {labels[1]}: {wins[0]}-{draws}-{wins[1]} (W-D-L), {points[0]:g}:{points[1]:g} points")
    print(json.dumps(dict(games=args.games, names=labels, wins=wins, draws=draws, points=points)))
    return 0
