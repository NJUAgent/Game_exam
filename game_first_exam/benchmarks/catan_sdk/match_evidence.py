"""Read the SDK's per-game evidence independently from simulator score rows."""
import hashlib
import json
from pathlib import Path

from instance_schema import MAX_TURNS, SETUP, TARGET

# SDK board_layout records for the frozen engine and seeds, excluding the random game ID.
BOARDS = {
    845449129: "4549d5a1e4fc32c029aa05e5260663691e1ae7e820ffa167a1fd8f10c41b98fb",
    556270901: "dbcf93a501fb6405e43a71fac083063d8558ab124b9330d5386d1852b651d36e",
    743161605: "49a69c9d6b3ed430f29165dac5faf99929c47b41b8bcf7d6cc7082e809535721",
    2097377682: "72f1d93c955742fd3134a46eb8598381e3d6e879247651b28445587b6930e6d6",
    413645621: "da0196933f45ce09730167d49601b59794bc1dbcf3e77b33160cfe865bfcc422",
    2083371949: "a8fc5e85d41cede6f0d10fb1f5f9aaa357a60e98f8ef948d98620bb3dbd91340",
    913120454: "2ae49799ab9f25c18b86eacaa483a6e005d03aa7786b1947d91e19db583491a5",
    129653338: "ca234fb90f135fdf26e01be8e58885b71f136d68cf64121043ae8d38af254b1a",
}
NAMES = {"C": "CityBot", "D": "DevCardBot", "H": "HeuristicBot", "X": "Controller"}


def folder(root, group, seed, seat):
    return Path(root) / "replays" / f"{group}-{seed}-{seat}"


def check_replay(root, row):
    seed, seat = row["seed"], row["seat"]
    directory = folder(root, row["group"], seed, seat)
    path, = [p for p in directory.glob("*.jsonl") if p.name != "index.jsonl"]
    raw = path.read_bytes()
    lines = raw.splitlines()
    start, board, end = (json.loads(lines[i]) for i in (0, 1, -1))
    game = start["game_id"]
    index = json.loads((directory / "index.jsonl").read_bytes())
    if (not game or path.stem != game or start["type"] != "game_start" or start["n_players"] != 4
            or start["player_names"] != [NAMES[ch] for ch in row["order"]]
            or start["seed"] != seed or end["seed"] != seed
            or end["game_id"] != game or board.pop("game_id") != game
            or end["type"] != "game_end" or index != {k: v for k, v in end.items() if k != "type"}):
        raise ValueError("SDK recording, lobby or index mismatch")
    if hashlib.sha256(json.dumps(board, sort_keys=True).encode()).hexdigest() != BOARDS[seed]:
        raise ValueError("Unexpected SDK board layout")
    for line in lines[2:-1]:
        event = json.loads(line)
        if event["type"] == "turn_state":
            if (event["game_id"] != game or event["turn"] != 1 or event["current_player_id"] != 0
                    or [p["id"] for p in event["players"]] != [0, 1, 2, 3]
                    or any(p["public_vp"] != SETUP or p["dev_cards"] for p in event["players"])):
                raise ValueError("Invalid post-setup state")
            break
    else:
        raise ValueError("Missing SDK turn record")
    vp = end["final_vp"]
    if (set(vp) != set("0123") or any(type(v) is not int or not SETUP <= v <= 22 for v in vp.values())
            or type(end["turn_number"]) is not int or end["turn_number"] != row["turns"]
            or end["hit_turn_limit"] is not row["turn_limit"]):
        raise ValueError("Invalid SDK final points or turn count")
    # The SDK breaks VP ties by lowest player id. A capped game has no winner.
    winner = end["winner_id"]
    if row["turn_limit"]:
        if winner is not None or end["winner_vp"] is not None or row["turns"] != MAX_TURNS + 1:
            raise ValueError("Unexpected winner at the turn limit")
    elif (type(winner) is not int or winner != max(range(4), key=lambda i: vp[str(i)])
          or type(end["winner_vp"]) is not int or end["winner_vp"] != vp[str(winner)]
          or end["winner_vp"] < TARGET):
        raise ValueError("Inconsistent native winner")
    own = vp[str(seat)]
    if (row["win"] != (seat == winner) or row["vp"] != own
            or row["place"] != 1 + sum(v > own for v in vp.values())):
        raise ValueError("SDK outcome and controller result disagree")
    return game, hashlib.sha256(raw).hexdigest()
