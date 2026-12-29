"""Derive standings by replaying trusted match events, never importing a controller."""
from hashlib import sha256
from itertools import combinations
import json
import math
import re
import tomllib

from league_game import start


def schedule_for(entries, cases):
    return [{"entries": pair, "case_index": i}
            for a, b in combinations(sorted(entries), 2)
            for i in range(len(cases)) for pair in ([a, b], [b, a])]


def replay(path, entries, digests, case, limit):
    events = iter(json.loads(line) for line in path.read_text().splitlines())

    def expect(record):
        if next(events, None) != record:
            raise ValueError(f"{path}: inconsistent {record['event']} event")

    def position(event, **fields):
        expect(dict(event=event, state_sha256=sha256(state.serialize().encode()).hexdigest(), **fields))

    expect(dict(event="match", entries=entries, controllers=digests, case=case))
    if None in digests:
        result = dict(outcome="forfeit", seat=None if digests == [None, None] else digests.index(None),
                      reason="invalid_submission")
    else:
        _, state, dice = start(case)
        position("initial", opening=case["opening"])
        while not state.is_terminal():
            seat = state.current_player()
            if state.is_chance_node():
                action = dice.choices(*zip(*state.chance_outcomes()))[0]
            else:
                decision = next(events, None)
                if not isinstance(decision, dict) or decision.get("event") != "decision" or decision.get("seat") != seat:
                    raise ValueError(f"{path}: missing decision for seat {seat}")
                elapsed, error, choice = decision["elapsed_s"], decision["error"], decision["choice"]
                if (type(elapsed) not in (int, float) or not math.isfinite(elapsed) or elapsed < 0
                        or error not in (None, "decision_timeout", "malformed_reply", "controller_exited")
                        or (elapsed >= limit) != (error == "decision_timeout")):
                    raise ValueError(f"{path}: inconsistent decision timing or failure")
                legal = {str(a): a for a in state.legal_actions()}
                if error or not isinstance(choice, str) or choice not in legal:
                    result = dict(outcome="forfeit", seat=seat, reason=error or "illegal_action")
                    break
                action = legal[choice]
            state.apply_action(action)
            position("action", seat=seat, action=action, ply=state.move_number())
        else:
            result = dict(outcome="native", returns=state.returns())
    expect(dict(event="result", **result))
    if next(events, None) is not None:
        raise ValueError(f"{path}: trailing events")
    if result["outcome"] == "native":
        points = [(1 + score) / 2 for score in result["returns"]]
    else:
        points = [float(result["seat"] == 1), float(result["seat"] == 0)]
    return dict(result, points=points, case=case)


def verify(output, official_cases, *, check_matches=False):
    raw = (output / "schedule.json").read_bytes()
    schedule = json.loads(raw)
    provenance = json.loads((output / "provenance.json").read_bytes())
    if sha256(raw).hexdigest() != provenance["schedule_sha256"] or provenance["open_spiel"] != "2.0.2":
        raise ValueError("League schedule or engine mismatch")
    entries = provenance["controllers"]
    cases = official_cases(schedule["track"], schedule["draw"])
    limit = schedule["move_seconds"]
    if (len(entries) < 2 or type(limit) is not int or limit < 1 or schedule["cases"] != cases
            or schedule["matches"] != schedule_for(entries, cases)):
        raise ValueError("Incomplete or inconsistent league schedule")
    for label, metadata in entries.items():
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", label):
            raise ValueError("Invalid league entry")
        source = output / "controllers" / f"{label}.py"
        digest = sha256(source.read_bytes()).hexdigest() if source.is_file() else None
        if digest != metadata["sha256"] or (digest is None and not metadata["author_trial"]):
            raise ValueError(f"{label}: changed or missing frozen source")
        if metadata["author_trial"]:
            from league_author import verified_controller

            task = output / "prepared" / label / f"{schedule['track']}-controller-standard"
            task_config = tomllib.loads((task / "task.toml").read_text())
            selection = task_config["metadata"]["instruction_selection"]
            config = json.loads((output / f"author-{label}.json").read_bytes())
            agent, = config["agents"]
            data, trial = verified_controller(output / "author-jobs" / label, task, agent)
            if (trial != metadata["author_trial"] or (data is None) != (digest is None)
                    or data is not None and sha256(data).hexdigest() != digest
                    or task_config["agent"]["timeout_sec"] != provenance["author_seconds"]
                    or selection["agent_type"] != "coding"
                    or selection["source_sha256"] != provenance["author_instruction_sha256"]):
                raise ValueError(f"{label}: programming evidence does not match the league entry")
    matches = []
    totals = dict.fromkeys(entries, 0.0)
    for index, row in enumerate(schedule["matches"], 1):
        pair = row["entries"]
        directory = output / "matches" / f"{index:03d}"
        result = replay(directory / "episode.jsonl", pair, [entries[e]["sha256"] for e in pair],
                        cases[row["case_index"]], limit)
        match = dict(row, **result, artifacts=str(directory.relative_to(output)))
        if check_matches and match != json.loads((directory / "match.json").read_bytes()):
            raise ValueError(f"{directory}: match verdict differs from replay")
        matches.append(match)
        for label, score in zip(pair, result["points"]):
            totals[label] += score
    standings = [dict(entry=label, points=score, rank=1 + sum(p > score for p in totals.values()))
                 for label, score in sorted(totals.items(), key=lambda item: (-item[1], item[0]))]
    return dict(track=schedule["track"], standings=standings, matches=matches)
