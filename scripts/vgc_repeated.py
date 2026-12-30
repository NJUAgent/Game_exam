"""Combine complete, isolated v2 game-report/summary.json files without altering Harbor records."""
import argparse
import json
import math
import statistics
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from game_first_exam.benchmarks.vgc.metric_rules import validate_metrics


def catalog(offline):
    suite = tomllib.loads((ROOT / "configs/game_suites/vgc.toml").read_text(encoding="utf-8"))
    tasks = {}
    for row in suite["tasks"]:
        task = ROOT / "game_first_exam/tasks/vgc" / row["name"]
        instance = json.loads((task / "tests/instance.json").read_bytes())
        if not offline or instance["opponent_policy"] != "llm":
            tasks[task.name] = ((task / "DIGEST").read_text().strip(), instance)
    return tasks


def wilson(wins, n):
    z = 1.95996398454
    center = wins + z*z / 2
    half = z * math.sqrt(wins * (1 - wins/n) + z*z / 4)
    return [max(0, (center - half) / (n + z*z)), min(1, (center + half) / (n + z*z))]


def aggregate(reports, tasks):
    seen = set()
    identities = set()
    results = {name: [] for name in tasks}
    for report in reports:
        if (report.get("harbor_version") != "0.31.0"
                or not all(report.get(k) is True for k in (
                    "complete", "score_complete", "evidence_complete", "require_isolation"))
                or len(report["trials"]) != report["expected_trials"]):
            raise ValueError("expected a complete restricted Harbor 0.31.0 report")
        for row in report["trials"]:
            name, trial = row["task"], row["trial"]
            if name not in tasks or not trial or trial in seen:
                raise ValueError("unknown task or duplicate trial")
            seen.add(trial)
            digest, instance = tasks[name]
            # Staging rewrites the restricted instruction and Harbor digest.
            # The instruction lock also retains the original checked-in exam digest.
            record = report["tasks"][name]
            if (record["instruction"]["exam_digest"] != digest or row["digest"] != record["digest"]
                    or row["observation_profile"] != "state-json-v2"
                    or row["primary_metric"] != "win" or row["benchmark"] != "vgc"
                    or not all(row.get(k) is True for k in ("valid", "score_valid", "evidence_complete"))):
                raise ValueError(f"invalid evidence or incompatible task for {trial}")
            # Team distribution and series length define separate leaderboards.
            # Verify them against each frozen task before comparing agent identities.
            conditions = dict(row["conditions"])
            for field in ("team_source", "games_per_episode"):
                if conditions.pop(field, None) != instance[field]:
                    raise ValueError(f"wrong {field} for {trial}")
            identities.add(json.dumps([report["agent"], report["model"], row["agent_info"],
                                       record["instruction"].get("extra_instructions"),
                                       record["instruction"].get("agent_prompt_template"),
                                       row["agent_type"], conditions], sort_keys=True))
            metrics = row["native_metrics"]
            complete = metrics["games_played"] == instance["games_per_episode"]
            truncated = complete and metrics["battle_results"][-1]["truncated"]
            validate_metrics(dict(metrics=metrics, steps=row["steps"], success=row["success"],
                                  terminated=complete and not truncated, truncated=truncated,
                                  **{"return": row["return"]}), instance)
            if row["primary_score"] != metrics["win"]:
                raise ValueError(f"score mismatch for {trial}")
            results[name].append(metrics)
    if len(identities) != 1:
        raise ValueError("missing or mixed agents, models or conditions")
    summary = {}
    for name, episodes in results.items():
        n = len(episodes) * tasks[name][1]["games_per_episode"]
        if n < 20:
            raise ValueError(f"{name} has only {n} scheduled battles")
        wins = sum(m["wins"] for m in episodes)
        rates = [m["win"] for m in episodes]
        summary[name] = dict(episodes=len(episodes), scheduled=n, wins=wins, rate=wins/n,
                             played=sum(m["games_played"] for m in episodes),
                             episode_sd=statistics.stdev(rates), wilson95=wilson(wins, n))
    if len({v["scheduled"] for v in summary.values()}) != 1:
        raise ValueError("unbalanced scheduled counts")
    formats = {}
    for name, result in summary.items():
        instance = tasks[name][1]
        key = f"{instance['team_source']}/{instance['games_per_episode']}"
        formats.setdefault(key, []).append(result["rate"])
    return dict(tasks=summary, macro_by_format={k: statistics.mean(v) for k, v in formats.items()},
                identity=json.loads(identities.pop()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="require the 16 local opponents/settings only")
    parser.add_argument("summaries", nargs="+", type=Path)
    args = parser.parse_args()
    output = aggregate((json.loads(path.read_bytes()) for path in args.summaries), catalog(args.offline))
    output["scope"] = "offline-16" if args.offline else "full-18"
    print(json.dumps(output, indent=2))
