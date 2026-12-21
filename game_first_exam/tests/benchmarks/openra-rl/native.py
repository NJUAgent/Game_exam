"""Regression test for the actual OpenRA engine, including the replay written by each match."""
from contextlib import contextmanager
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

sys.path[:0] = ["/check", "/runtime"]
from instance_schema import NATIVE, SEEDS, GROUPS
from match_evidence import check_replay, replay_path
from metric_rules import grade_rows
import program


@contextmanager
def controller():
    deployed = False

    def act(method, obs):
        nonlocal deployed
        assert method == "act" and obs["map_info"]["map_name"] == "Singles"
        if not deployed:
            unit = next(u for u in obs["units"] if u["type"] == "mcv")
            deployed = True
            return [{"action": "deploy", "actor_id": unit["actor_id"]}]
        if any(b["type"] == "fact" for b in obs["buildings"]):
            return [{"action": "surrender"}]
        assert obs["tick"] < 500, "Deployment failed"
        return []

    yield act


def read_match(directory, row):
    path = replay_path(directory, row["group"], row["seed"])
    assert check_replay(path, row["group"], row["seed"]) == row["replay_sha256"]
    assert row["result"] == "lose" and row["win"] is False
    players = re.findall(rb"\t(?:FactionId|SpawnPoint): ([^\n]+)", path.read_bytes().rsplit(b"Root:\n", 1)[1])
    assert len(players) == 4
    return players


with TemporaryDirectory() as tmp:
    directory = Path(tmp)
    matches = list(program.run(NATIVE, controller, directory))
    assert [(r["group"], r["seed"]) for r in matches] == [(g, s) for g in GROUPS for s in SEEDS]
    openings = {}
    for row in matches:
        players = read_match(directory, row)
        print(row["group"], row["seed"], row["result"], players)
        openings[row["group"], row["seed"]] = players
    first = next(program.run(NATIVE, controller, directory))
    assert read_match(directory, first) == openings[GROUPS[0], SEEDS[0]]
    metrics = grade_rows({"native": NATIVE, "max_steps": 9},
                         [dict(row, program_sha256="0" * 64) for row in matches])
    assert metrics["losses"] == 9 and metrics["invalid"] == 0 and metrics["win_rate"] == 0
    print("Verified native schedule and repeated opening", metrics)
