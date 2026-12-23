"""Replay the upstream Harbor oracle_v4 fixture through the public game client."""
import gzip
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ACTIONS_SHA256 = "eeb0b972ba57eb29c9d3af4df460bb7eea5978d5394141c1930033ff92ffe73e"
REFERENCE = json.loads((HERE / "reference_scores.json").read_bytes())


def records():
    data = (HERE / "actions_s1.jsonl.gz").read_bytes()
    if hashlib.sha256(data).hexdigest() != ACTIONS_SHA256:
        raise ValueError("FM-Bench seed-1 oracle recording has changed")
    for line in gzip.decompress(data).splitlines():
        record = json.loads(line)
        # stop_id is a consistency check, never a command to the simulator.
        action = json.dumps({"tool": record["tool"], "args": record["args"]}, separators=(",", ":"))
        yield record["stop_id"], action


def replay(client):
    state = client.observe()
    for step, (stop, command) in enumerate(records()):
        if state["done"] or state["step"] != step or state["observation"]["packet"]["stop_id"] != stop:
            raise RuntimeError(f"Oracle diverged before command {step + 1} at {stop}")
        state = client.step(command, expected_step=step)
        reply = state["observation"]["reply"]
        if not reply["ok"]:
            raise RuntimeError(f"Oracle command {step + 1} rejected at {stop}: {reply.get('error')}")
    packet = state["observation"]["packet"]
    if not (state["done"] and packet.get("game_over") and packet.get("settle_reason") == "completed"
            and packet.get("s_final") == REFERENCE["exact"]["1"]):
        raise RuntimeError("Live settlement differs from the upstream seed-1 oracle")
    return packet


if __name__ == "__main__":
    from game_client import GameClient

    print(replay(GameClient(request_timeout=600)))
