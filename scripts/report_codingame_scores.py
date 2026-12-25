#!/usr/bin/env python3
"""Summarize complete CodinGame arena series without changing match records."""
import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
from statistics import mean

from run_codingame_arena import (
    EVIDENCE_SCHEMA, GAME, fixed_opponent, match_receipt, native_result, scheduled_matches, series_summary,
)
from match import score

# Only include games whose referee scores have meaningful magnitudes.
MARGIN_GAMES = {"ants", "kitchen", "meanmax", "olymbits", "potions", "seabed"}


def margin_score(gap, scale):
    return 50 + 50 * (gap / (scale + abs(gap)))


def load_scales(path):
    if path is None:
        return {}, None
    payload = path.read_bytes()
    spec = json.loads(payload)
    if set(spec) != {"schema", "games"} or spec["schema"] != "codingame-margin/1.0":
        raise ValueError("Invalid margin calibration schema")
    for exam, record in spec["games"].items():
        if (exam not in MARGIN_GAMES or set(record) != {"revision", "scale", "calibration"}
                or type(record["scale"]) not in (int, float) or not 0 < record["scale"] < math.inf
                or not isinstance(record["revision"], str) or not record["revision"]
                or not isinstance(record["calibration"], str) or not record["calibration"]):
            raise ValueError(f"Invalid calibrated margin for {exam}")
    return spec["games"], hashlib.sha256(payload).hexdigest()


def schedule_digest(roster):
    comparison = {key: roster[key] for key in ("exam", "revision", "seeds", "case_sha256", "case_targets")}
    comparison["fixed_opponents"] = [entrant["fixed_pool"] for entrant in roster["entrants"] if "fixed_pool" in entrant]
    return hashlib.sha256(json.dumps(comparison, sort_keys=True).encode()).hexdigest()


def unique_fields(pairs):
    record = dict(pairs)
    if len(record) != len(pairs):
        raise ValueError("Duplicate JSON field in arena records")
    return record


def same_record(actual, expected):
    # Python equality alone treats True, 1 and 1.0 as interchangeable.
    return json.dumps(actual, sort_keys=True, allow_nan=False) == json.dumps(
        expected, sort_keys=True, allow_nan=False)


def verify_roster(path, roster, track, catalog):
    exam = roster["exam"]
    tested = catalog["tested_seats"]
    fixed = exam in catalog["fixed_opponent_games"]
    entrants = roster["entrants"]
    config = json.loads((GAME / "exams.json").read_text())[exam]
    if (roster["track"] != track or roster["purpose"] != "practice_then_submit"
            or exam not in catalog["games"] or roster["revision"] != config["revision"]
            or roster["tested_seats"] != tested or len(entrants) != tested + fixed
            or len(entrants) != config["seats"]):
        raise ValueError(f"Incompatible {track} series: {path}")

    proofs = roster["practice_proofs"]
    if len(proofs) != tested or len({proof["trial"] for proof in proofs}) != tested:
        raise ValueError(f"Missing distinct author trials: {path}")
    for i, entrant in enumerate(entrants):
        name = f"policy-{i}.py"
        digest = hashlib.sha256((path / name).read_bytes()).hexdigest()
        if entrant["file"] != name or entrant["sha256"] != digest:
            raise ValueError(f"Changed frozen policy: {path / name}")
        if i == tested:
            _, _, pool = fixed_opponent(exam, roster["revision"], "strong")
            if entrant["fixed_pool"] != pool or digest != pool["sha256"]:
                raise ValueError("Ranked Ants requires the frozen strong opponent")
            continue
        proof = proofs[i]
        cutoff = proof["cutoff"]
        if (proof["source_sha256"] != digest or proof["completed_practice_matches"] < 1
                or cutoff["trial"] != Path(proof["trial"]).name
                or cutoff["reason"] not in {"agent_end", "deadline"}
                or not 0 <= cutoff["elapsed_s"] <= cutoff["stopped_s"] <= 600
                or cutoff["budget_s"] != 600):
            raise ValueError(f"Invalid policy or 600-second cutoff proof: {path / name}")

    cases, targets, seeds = roster["case_sha256"], roster["case_targets"], roster["seeds"]
    if len(entrants) == 1:
        if seeds or len(set(cases)) != len(cases) or len(cases) != len(targets):
            raise ValueError(f"Invalid case schedule: {path}")
        for i, (digest, target) in enumerate(zip(cases, targets)):
            case = path / "cases" / f"case-{i + 1:03d}.json"
            if hashlib.sha256(case.read_bytes()).hexdigest() != digest:
                raise ValueError(f"Changed frozen case: {case}")
            if exam in {"selenia", "bender"}:
                if type(target) is not int or target <= 0:
                    raise ValueError(f"Invalid optimization target: {case}")
            elif target is not None:
                raise ValueError(f"Unexpected binary game target: {case}")
    elif (cases or targets or len(set(seeds)) != len(seeds) or config["practice_seed"] in seeds
          or any(type(seed) is not int or not -(2**63) <= seed < 2**63 for seed in seeds)):
        raise ValueError(f"Invalid seed schedule: {path}")


def verified_series(path, track, catalog):
    roster_raw = (path / "roster.json").read_bytes()
    roster = json.loads(roster_raw, object_pairs_hook=unique_fields)
    receipt_path = path / "evidence.json"
    if not receipt_path.is_file():
        raise FileNotFoundError(f"Missing {receipt_path}. Run the complete arena with updated seat images.")
    evidence = json.loads(receipt_path.read_bytes(), object_pairs_hook=unique_fields)
    if (evidence["schema"] != EVIDENCE_SCHEMA
            or evidence["roster_sha256"] != hashlib.sha256(roster_raw).hexdigest()):
        raise ValueError(f"Unbound arena roster: {path}")
    verify_roster(path, roster, track, catalog)
    schedule = list(scheduled_matches(roster))
    results = json.loads((path / "results.json").read_bytes(), object_pairs_hook=unique_fields)
    records = evidence["matches"]
    if (len(schedule) < max(20, roster["minimum_games"])
            or not isinstance(results, list) or not isinstance(records, list)
            or len(results) != len(schedule) or len(records) != len(schedule)):
        raise ValueError(f"Incomplete {track} series: {path}")

    rows = []
    for index, scheduled in enumerate(schedule):
        directory = path / f"match-{index:03d}"
        raw = (directory / "game.json").read_bytes()
        receipt = match_receipt(directory, index, scheduled, roster["entrants"], raw)
        if not same_record(records[index], receipt):
            raise ValueError(f"Conflicting match evidence: {directory}")
        row = native_result(roster["exam"], index, scheduled, raw)
        stored = results[index]
        for key, value in row.items():
            if key not in stored or not same_record(stored[key], value):
                raise ValueError(f"Missing or conflicting {key}: {directory}")
        if len(roster["entrants"]) > 1 and "native_points" in stored:
            raise ValueError(f"Unexpected native_points: {directory}")
        rows.append(row)
    summary = json.loads((path / "summary.json").read_bytes(), object_pairs_hook=unique_fields)
    for key, value in series_summary(roster["entrants"], rows).items():
        if key not in summary or not same_record(summary[key], value):
            raise ValueError(f"Missing or conflicting summary {key}: {path}")
    return roster, rows


def summarize_series(path, track, catalog, scales):
    roster, rows = verified_series(path, track, catalog)
    exam, tested = roster["exam"], catalog["tested_seats"]
    seats = len(roster["entrants"])
    if exam in catalog["fixed_opponent_games"] and any(
        row["scores"][row["order"].index(tested)] < 0 for row in rows
    ):
        raise ValueError("Ranked Ants requires Harvest to finish every match")

    if seats == 1:
        credits = [row["credit"][0] for row in rows]
        return exam, {"games": len(rows), "points": [100 * mean(credits)], "margin_points": None,
                      "schedule_sha256": schedule_digest(roster)}

    groups = defaultdict(list)
    for row in rows:
        order = row["order"]
        scores = tuple(row["scores"][order.index(i)] for i in range(seats))
        groups[row["seed"]].append((scores, row["timeout"]))

    points = [100 * mean(mean(score(scores, i) for scores, _ in matches)
                         for matches in groups.values()) for i in range(tested)]
    result = {"games": len(rows), "points": points, "margin_points": None,
              "schedule_sha256": schedule_digest(roster)}
    calibration = scales.get(exam)
    if track == "one" or calibration is None:
        return exam, result
    if calibration["revision"] != roster["revision"]:
        raise ValueError(f"Margin calibration is for another referee revision: {exam}")
    usable = [matches for matches in groups.values()
              if all(not timeout and min(scores) >= 0 for scores, timeout in matches)]
    result["margin_seeds"] = len(usable)
    if usable:
        def compare(i, j, transform):
            return mean(mean(transform(scores[i] - scores[j]) for scores, _ in matches)
                        for matches in usable)

        scale = calibration["scale"]
        result["native_mean_gaps"] = [
            [None if i == j else compare(i, j, lambda gap: gap) for j in range(seats)]
            for i in range(seats)
        ]
        result["margin_points"] = [
            mean(compare(i, j, lambda gap: margin_score(gap, scale))
                 for j in range(seats) if i != j)
            for i in range(seats)
        ]
    return exam, result


def make_report(track, entrants, paths, margin_file=None):
    catalog = json.loads((GAME / "tracks.json").read_text())[track]
    if len(entrants) != catalog["tested_seats"] or len(set(entrants)) != len(entrants):
        raise ValueError("Supply distinct entrant labels in the shared arena entrant order")
    scales, calibration_sha256 = load_scales(margin_file)
    exams = {}
    for path in paths:
        exam, result = summarize_series(path, track, catalog, scales)
        if exam in exams:
            raise ValueError(f"Multiple series for {exam}")
        exams[exam] = result
    complete = set(exams) == set(catalog["games"])
    margins = [exam["margin_points"] for exam in exams.values() if exam["margin_points"] is not None]
    return {
        "schema": "codingame-score-report/1.0",
        "track": track,
        "entrants": entrants,
        "exam_results": exams,
        "missing_exams": [exam for exam in catalog["games"] if exam not in exams],
        "points": [mean(exam["points"][i] for exam in exams.values()) for i in range(len(entrants))]
        if complete else None,
        "margin_points": [mean(exam[i] for exam in margins) for i in range(len(entrants))] if complete and margins else None,
        "margin_exam_count": len(margins),
        "margin_calibration_sha256": calibration_sha256,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--track", required=True, choices=("one", "two", "three"))
    parser.add_argument("--entrant", action="append", required=True, help="Label in the shared arena entrant order")
    parser.add_argument("--margin-calibration", type=Path)
    parser.add_argument("series", type=Path, nargs="+")
    args = parser.parse_args()
    try:
        result = make_report(args.track, args.entrant, args.series, args.margin_calibration)
    except (ValueError, OSError, KeyError, TypeError, AttributeError, IndexError, OverflowError) as error:
        parser.error(str(error))
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
