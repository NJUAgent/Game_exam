"""Check frozen game rankings against a manual family mean and invalid inputs.

With no job directory use only synthetic scores. With a complete job, recompute
the reporting groups from the frozen instances without modifying Harbor records.
"""
import copy
from fractions import Fraction
import json
import math
from pathlib import Path
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from game_reports import aggregate
from game_conditions import group_keys, report_record


def check(game, folder=None):
    suite = tomllib.loads((ROOT / "configs/game_suites" / (game + ".toml")).read_text())
    plan = {}
    for item in suite["tasks"]:
        name = item["name"]
        task = ROOT / "game_first_exam/tasks" / game / name
        spec = json.loads((task / "tests/instance.json").read_bytes())
        digest = (task / "DIGEST").read_text().strip()
        plan[name] = report_record(spec, "standard", digest)
        assert item["family"] == plan[name]["family"]
    full = 1 if game in ("ptcg", "vgc") else 100
    if folder is None:
        trials = [dict(task=name, valid=True, steps=1, success=i % 2,
                       native_metrics={row["metric_spec"]["primary"]: full * (i % 2)})
                  for i, (name, row) in enumerate(plan.items())]
    else:
        stored = json.loads((folder / "game-report/summary.json").read_bytes())
        assert stored["tasks"].keys() == plan.keys() and stored["complete"]
        trials = stored["trials"]
        for name, record in stored["tasks"].items():
            assert record["instruction"]["exam_digest"] == plan[name]["digest"]
            assert record["observation_profile"] == plan[name]["observation_profile"]

    def scores(rows, records=plan):
        return aggregate(copy.deepcopy(rows), records)

    def reject_incomplete(rows):
        result = scores(rows)
        assert not result["complete"]
        assert all(g["macro_primary_score"] is None for g in result["benchmarks"].values()
                   if not g["complete"])

    def compare(rows):
        result = scores(rows)
        assert result["complete"]
        expected = {}
        for row in rows:
            name = row["task"]
            spec = plan[name]
            value = row["native_metrics"][spec["metric_spec"]["primary"]]
            families = expected.setdefault(groups[name], {})
            families.setdefault(spec["family"], []).append(Fraction(str(value)))
        actual = {k: v["macro_primary_score"] for k, v in result["benchmarks"].items()}
        assert actual.keys() == expected.keys()
        for key, families in expected.items():
            hand = sum(sum(v) / len(v) for v in families.values()) / len(families)
            assert math.isclose(actual[key], float(hand))
        return actual

    groups = dict(group_keys(plan))
    actual = compare(trials)
    assert compare(trials[::-1]) == actual
    for index in range(len(trials)):
        sample = copy.deepcopy(trials)
        for i, row in enumerate(sample):
            primary = plan[row["task"]]["metric_spec"]["primary"]
            row["success"] = int(i == index)
            row["native_metrics"][primary] = full * row["success"]
        compare(sample)
        reject_incomplete(trials[:index] + trials[index+1:])
    for same in (0, full):
        tied = copy.deepcopy(trials)
        for row in tied:
            row["success"] = int(bool(same))
            row["native_metrics"][plan[row["task"]]["metric_spec"]["primary"]] = same
        assert set(compare(tied).values()) == {same}
    for category in ("submission", "environment", "evidence", "infrastructure"):
        invalid = copy.deepcopy(trials)
        invalid[0].update(valid=False, error_category=category)
        reject_incomplete(invalid)
    for value in (None, math.nan, math.inf, -math.inf):
        bad = copy.deepcopy(trials)
        if value is None:
            bad.append(bad[0])
        else:
            primary = plan[bad[0]["task"]]["metric_spec"]["primary"]
            bad[0]["native_metrics"][primary] = value
        try:
            scores(bad)
        except ValueError:
            continue
        raise AssertionError("invalid or duplicate score accepted")
    for key in ("observation_profile", "format"):
        split = copy.deepcopy(plan)
        for i, item in enumerate(split.values()):
            item["conditions"] = {"mode": "standard"}
            if key == "format":
                item["conditions"]["format"] = "a" if i else "b"
            elif not i:
                item[key] = "different-observation"
        assert len(scores(trials, split)["benchmarks"]) == 2
    print("fixture" if folder is None else "record", game, len(plan), actual, "PASS")


if __name__ == "__main__":
    check(sys.argv[1], Path(sys.argv[2]) if len(sys.argv) > 2 else None)
