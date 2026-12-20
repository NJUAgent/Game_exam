"""Round-trip every planning clue from a fresh public observation and verify game outcomes."""
from collections import Counter
from pathlib import Path
import json
import re
import sys
import tomllib

root = Path(__file__).resolve().parents[3]
bench = root / "benchmarks/witnessbench"
tasks = root / "tasks/witnessbench"
sys.path[:0] = [str(root / "runtime"), str(bench)]
from adapter import Adapter, LEVEL_BUDGET
from instance_schema import CASES, PLANNING
from metric_rules import validate_metrics
from witness_env.base import load_level_configs


def read_board(text):
    """Recover engine (x, y) coordinates using only public board text."""
    def point(row, col):
        return [int(col), int(row)]

    rows, cols = map(int, re.search(r"Grid: (\d+)×(\d+)", text).groups())
    start = point(*re.search(r"Start:\s*\((\d+),(\d+)\)", text).groups())
    end = point(*re.search(r"End:\s*\((\d+),(\d+)\)", text).groups())
    edges = []
    for r, c, y, x in re.findall(r"between \(r=(\d+), c=(\d+)\) and \(r=(\d+), c=(\d+)\)", text):
        edges.append([point(r, c), point(y, x)])
    data = dict(cols=cols - 1, rows=rows - 1, start=start, end=end, breakpoints=sorted(edges))
    assert edges and start != end
    nodes = re.findall(r"\((\d+),(\d+)\) \[not visited\]", text)
    if nodes:
        data["dots"] = sorted(point(r, c) for r, c in nodes)
    for clue in ("triangle count", "star color", "square color", "estates value"):
        cells = re.findall(r"  \((\d+),(\d+)\): " + clue + r"=(\d+)", text)
        if cells:
            field = clue.split()[0].rstrip("s") + "s"
            data[field] = {f"{c},{r}": int(k) for r, c, k in cells}
    for clue in ("eraser", "wattles"):
        cells = re.findall(r"  \((\d+),(\d+)\): " + clue, text)
        if cells:
            data[clue.rstrip("s") + "s"] = sorted(point(r, c) for r, c in cells)
    return data


def key(board):
    return json.dumps(board, sort_keys=True)


def check_task(case, pair, seen):
    task = tasks / f"witnessbench-plan-{case}-i01-standard"
    cfg = json.loads((task / "tests/instance.json").read_text())
    assert (cfg["family"], cfg["max_steps"]) == PLANNING[case]
    assert cfg["game_id"] == case and cfg["max_steps"] == LEVEL_BUDGET * 10
    assert "boards.json" not in (task / "environment/Dockerfile").read_text()
    assert "boards.json" not in (task / "tests/Dockerfile").read_text()
    assert "/boards.json /srv/boards.json" in (task / "environment/sim/Dockerfile").read_text()
    reference = iter(json.loads((task / "solution/actions.json").read_text()))
    adapter = Adapter(cfg)
    assert adapter.fingerprint() == cfg["initial_state_sha256"]
    for idx, levels in enumerate(pair):
        assert len(levels) == 5
        native = case.split("-")[idx]
        for j, level in enumerate(levels):
            done = idx * 5 + j
            obs = adapter.observe()
            assert set(obs) == {"board", "progress", "won"} and not obs["won"]
            assert obs["progress"] == f"{done}/10 levels"
            assert obs["board"].startswith(f"Set {idx+1}/2 ({native})")
            assert "actions.json" not in obs["board"] and "boards.json" not in obs["board"]
            # Equality also rejects any additional answer field in a layout.
            assert read_board(obs["board"]) == level, (case, done)
            frozen = key(level)
            assert frozen not in seen
            seen.add(frozen)
            if native.startswith("tw"):
                assert level["dots"] and len(set(level["squares"].values())) >= 2
                assert len(level["stars"]) >= 4 and len(level["triangles"]) >= 8
                assert (native == "tw13") == ("erasers" in level)
                markers = [set(level[field]) for field in ("stars", "squares", "triangles")]
                markers.append({f"{x},{y}" for x, y in level.get("erasers", [])})
                assert len(set.union(*markers)) == sum(map(len, markers))
            elif native == "fv03":
                assert len(level["estates"]) >= 3 and len(set(level["estates"].values())) > 1
            else:
                assert native == "fv04" and len(level["wattles"]) >= 6
            for action in ("RESET", "ACTION5"):
                event = adapter.step(action)
                assert not event.terminated and not event.truncated and event.reward == 0
                assert adapter.completed == done and not adapter.success()
                assert read_board(adapter.observe()["board"]) == level
            assert adapter.level_steps == 2
            for action in reference:
                event = adapter.step(action)
                assert not event.truncated
                if action == "ACTION5":
                    assert bool(event.terminated) == (done == 9)
                    assert adapter.completed == done + 1 and event.reward == 1
                    break
                assert not event.terminated and event.reward == 0
            else:
                raise AssertionError((case, done, "missing confirmation"))
    assert next(reference, None) is None and adapter.success()
    validate_metrics({"success": True, "metrics": adapter.metrics(), "sim_error": False}, cfg)
    adapter.close()

    adapter = Adapter(cfg)
    for i in range(LEVEL_BUDGET):
        event = adapter.step("RESET")
        assert not event.terminated and not event.truncated
    assert adapter.offset == 1
    for _ in range(9):
        event = adapter.step("SKIP")
    assert event.terminated and adapter.metrics()["map_results"] == [0] * 10
    assert adapter.metrics()["levels_completed"] == 0 and not adapter.success()
    validate_metrics({"success": False, "metrics": adapter.metrics(), "sim_error": False}, cfg)
    adapter.close()
    print(case, "10/10 public layouts recovered and solved, reset-only run scored zero")


def main():
    suites = root.parent / "configs/game_suites"
    current = tomllib.loads((suites / "witnessbench.toml").read_text())["tasks"]
    legacy = tomllib.loads((suites / "witnessbench-legacy.toml").read_text())["tasks"]
    assert len(current) == 10 and len(legacy) == 14
    assert Counter(row["family"] for row in current) == {"fv": 5, "tw": 5}
    anchors = {f"witnessbench-maps-{name}-i01-standard" for name in ("fv01-fv02", "tw08-tw11")}
    advanced = {f"witnessbench-plan-{name}-i01-standard" for name in PLANNING}
    names = {row["name"] for row in current}
    assert names == anchors | advanced
    assert names.isdisjoint(row["name"] for row in legacy)
    boards = json.loads((bench / "boards.json").read_text())
    assert set(boards) == set(PLANNING)
    seen = {key(layout) for game in CASES for layout in load_level_configs(game)}
    original = len(seen)
    for case, pair in boards.items():
        assert len(pair) == 2
        check_task(case, pair, seen)
    assert len(seen) - original == 80


if __name__ == "__main__":
    main()
