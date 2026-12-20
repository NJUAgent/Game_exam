"""Compute xx142 progression v1 from complete GameRecords reports, without modifying them."""

import argparse
import json
from pathlib import Path

TASKS = Path(__file__).resolve().parents[3] / "tasks/xx142"
POINTS = dict(echo=2, fork=4, parity=6, passage=8, toggles=12, relay=16, rings=22, core=30)


def progression(reports):
    wins = {}
    identity = None
    for report in reports:
        current = tuple(report[k] for k in ("agent", "model", "report_runner_version", "report_code_sha256"))
        if identity is not None and current != identity:
            raise ValueError("Mixed agents, models or report versions")
        identity = current
        rows = report["trials"]
        if report["complete"] is not True or not rows or set(report["tasks"]) != {r["task"] for r in rows}:
            raise ValueError("Incomplete report")
        for row in rows:
            family = row["family"]
            task = row["task"]
            if family not in POINTS or family in wins or task != f"xx142-{family}-i01-standard":
                raise ValueError("Unknown or duplicate level")
            record = report["tasks"][task]
            digest = (TASKS / task / "DIGEST").read_text().strip()
            if (record["benchmark"] != "xx142" or record["family"] != family
                    or record["digest"] != digest or row["digest"] != digest):
                raise ValueError("Different suite or frozen task")
            win = row["primary_score"]
            if (row["valid"] is not True or row["primary_metric"] != "win"
                    or type(win) not in (int, float) or win not in (0, 1)
                    or row["success"] != win or row["native_metrics"]["win"] != win):
                raise ValueError("Invalid trial or inconsistent exit result")
            wins[family] = int(win)
    if set(wins) != set(POINTS):
        raise ValueError("All eight independent levels are required")
    earned = {family: weight * wins[family] for family, weight in POINTS.items()}
    return {"metric": "xx142-progression/1", "points": earned, "score": sum(earned.values()),
            "cleared": sum(wins.values()), "clear_rate": sum(wins.values()) / len(POINTS)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summaries", type=Path, nargs="+", help="GameRecords game-report/summary.json files")
    print(json.dumps(progression(json.loads(p.read_text()) for p in parser.parse_args().summaries), indent=2))
