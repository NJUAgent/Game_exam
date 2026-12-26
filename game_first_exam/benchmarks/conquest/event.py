"""Freeze the schedule before the first move. A failed run leaves a partial audit directory."""
import json

from adapter import digest, duel
from metric_rules import schedule, score


def save(path, obj):
    with path.open("x") as f:
        json.dump(obj, f, indent=2, allow_nan=False)
        f.write("\n")


def play(out, bots, seeds):
    plan = schedule(list(bots), seeds)
    hashes = {name: digest(raw) for name, raw in bots.items()}
    save(out / "schedule.json", dict(hashes=hashes, games=plan))
    games = []
    for slot in plan:
        sources = [bots[a] for a in slot["players"]]
        if list(map(digest, sources)) != [hashes[a] for a in slot["players"]]:
            raise RuntimeError("entry changed")
        stem = f"game-{slot['id']:04d}"
        game = duel(sources, slot["seed"], out / (stem + ".log.gz"))
        row = {**slot, **game}
        save(out / (stem + ".json"), row)
        games.append(row)
    return dict(games=games, **score(bots, games))
