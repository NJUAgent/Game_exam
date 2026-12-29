"""Validate Arena results against native engine evidence."""
import csv
import hashlib
import json
from pathlib import Path
import re
from struct import unpack_from
import sys

from instance_schema import PROTOCOL as ARENA_PROFILE

CHARACTER = "GARNET"
NATIVE_COACH = "MctsAi23i"
ROUND_COUNTS = {"practice": 1, "arena": 3}


def match_round_count(match):
    if (match["league"] not in ROUND_COUNTS or match["track"] != "rushdown"
            or match["character"] != CHARACTER or match["p1"] == match["p2"]
            or any(not re.fullmatch(r"[A-Za-z][A-Za-z0-9-]{0,31}", match[side])
                   or match[side].lower() == "keyboard" for side in ("p1", "p2"))):
        raise ValueError("expected a GARNET Arena practice or tournament match")
    return ROUND_COUNTS[match["league"]]


def controller_sides(match):
    return {side for side in (1, 2)
            if match["league"] == "arena" or match[f"p{side}"] != NATIVE_COACH}


def read_native_match(log, match):
    rounds = match_round_count(match)
    point_file, = (log / "point").glob("*.csv")
    prefix = f"HPMode_{match['p1']}_{match['p2']}_"
    if not re.fullmatch(re.escape(prefix) + r"\d{4}\.\d\d\.\d\d-\d\d\.\d\d\.\d\d", point_file.stem):
        raise ValueError("native point filename disagrees with player seats")
    with point_file.open(newline="") as stream:
        points = [tuple(map(int, row)) for row in csv.reader(stream)]
    if len(points) != rounds or any(len(row) != 4 or row[0] != i or not 1 <= row[3] <= 3600
                                    or not 0 <= min(row[1:3]) <= max(row[1:3]) <= 400
                                    or row[3] < 3600 and min(row[1:3]) != 0
                                    for i, row in enumerate(points, 1)):
        raise ValueError(f"invalid {rounds}-round native point CSV")
    replay, = (log / "replay").glob("*.dat")
    if replay.stem != point_file.stem:
        raise ValueError("native point and replay identities disagree")
    check_recording(replay, match_rounds({"rounds": points}))
    return {"points": points, "match": match, "recording_sha256": hashlib.sha256(replay.read_bytes()).hexdigest(),
            "point_sha256": hashlib.sha256(point_file.read_bytes()).hexdigest()}


def match_rounds(match):
    return [dict(round=n, p1_hp=hp1, p2_hp=hp2, elapsed_frames=frames)
            for n, hp1, hp2, frames in match["rounds"]]


def check_recording(replay, rounds):
    # 7.1 HP mode: two GARNET headers, then two 20-byte player records per frame.
    expected_size = 24 + sum(row["elapsed_frames"] for row in rounds) * 40
    with replay.open("rb") as stream:
        data = stream.read(expected_size + 1)
    if len(data) != expected_size or unpack_from(">6i", data) != (-1, 400, 0) * 2:
        raise ValueError("replay size or character header disagrees with the verified match")
    end = 24
    for row in rounds:
        end += row["elapsed_frames"] * 40
        recorded = [max(0, unpack_from(">i", data, end - offset)[0]) for offset in (37, 17)]
        if recorded != [row["p1_hp"], row["p2_hp"]]:
            raise ValueError(f"replay HP disagrees with verified round {row['round']}")


def verify_evidence(folder, match):
    native = read_native_match(folder / "engine/log", match)
    recorded = json.loads((folder / "match-result.json").read_text())
    callbacks = recorded.pop("callbacks")
    points = [list(row) for row in native["points"]]
    if recorded != {**native, "points": points}:
        raise ValueError("engine result disagrees with native CSVs")
    expected = {str(side) for side in controller_sides(match)}
    if set(callbacks) != expected:
        raise ValueError("missing or unknown callback evidence")
    arena = match["league"] == "arena"
    exits = json.loads((folder / "controller-exits.json").read_text())
    if set(exits) != expected or any(type(code) is not int for code in exits.values()):
        raise ValueError("missing or invalid controller exit evidence")
    forfeits = []
    missing = {}
    for side, record in sorted(callbacks.items()):
        failed = record["controller_disconnected"]
        # Native real-time notifyAll() may run while a seat is still processing.
        # A missing notification is not a contradictory one. The complete CSV
        # and DAT above are mandatory even for disconnected seats.
        observed = record["round_results"]
        if (type(failed) is not bool or not isinstance(observed, list)
                or observed != [row for row in points if row in observed]
                or type(record["callbacks"]) is not int or not 1 <= record["callbacks"] <= sum(p[3] for p in points)):
            raise ValueError("native round callbacks disagree with the point CSV")
        missing[side] = [row[0] for row in points if row not in observed]
        if failed or exits[side] != 0:
            if not arena:
                raise ValueError("controller failed")
            forfeits.append(match[f"p{side}"])
    if arena:
        native["forfeits"] = forfeits
    native.update(missing_round_callbacks=missing, callbacks=callbacks, exits=exits)
    return native


if __name__ == "__main__":
    print(json.dumps(verify_evidence(Path(sys.argv[1]), json.loads(sys.argv[2]))))
