"""Run the native SDK against the full frozen schedule without a model."""
from contextlib import contextmanager
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path[:0] = ["/check", "/runtime"]
from catan.models.state import GameState, TradeProposal
from catan.players.basic_player import BasicPlayer
from instance_schema import schedule
from match_evidence import check_replay, folder
from metric_rules import grade_rows
import program


@contextmanager
def controller():
    player = None

    def call(method, *args):
        nonlocal player
        if method == "init":
            player = BasicPlayer(*args)
            return True
        state = GameState.model_validate(args[0])
        extra = [TradeProposal.model_validate(x) if isinstance(x, dict) else x for x in args[1:]]
        return getattr(player, method)(state, *extra).model_dump(mode="json")
    yield call


spec = json.loads(Path("/instance.json").read_bytes())
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    rows = []
    for row in program.run(spec["native"], controller, root):
        assert "invalid" not in row
        assert check_replay(root, row) == (row["game_id"], row["replay_sha256"])
        rows.append(dict(row, program_sha256="a" * 64))
    assert [(r["group"], r["seed"], r["seat"], r["order"]) for r in rows] == list(schedule(spec["native"]))
    metrics = grade_rows(spec, rows)
    assert metrics["invalid"] == 0 and metrics["wins"] + metrics["losses"] + metrics["turn_limits"] == 80
    print("Native results", json.dumps(metrics))
    # Corrupt the SDK's own game_end and index together. The controller result must still agree.
    r = rows[0]
    path = folder(root, r["group"], r["seed"], r["seat"])
    file = path / (r["game_id"] + ".jsonl")
    lines = file.read_bytes().splitlines()
    end = json.loads(lines[-1])
    end["final_vp"][str(r["seat"])] += 1
    lines[-1] = json.dumps(end).encode()
    file.write_bytes(b"\n".join(lines) + b"\n")
    del end["type"]
    (path / "index.jsonl").write_text(json.dumps(end))
    try:
        check_replay(root, r)
    except ValueError:
        print("Rejected inconsistent native result")
    else:
        raise AssertionError("Native result mismatch accepted")
