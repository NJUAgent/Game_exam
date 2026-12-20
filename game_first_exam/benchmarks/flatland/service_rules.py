"""Public service obligations, evaluated after each native train movement."""
import json
from pathlib import Path

CONTRACTS = json.loads(Path(__file__).with_name("services.json").read_text())


class Schedule:
    def __init__(self, contract):
        self.contract = contract
        self.arrivals = [None] * contract["train_count"]
        self.streak = [0] * len(contract["station_calls"])
        self.longest = self.streak.copy()
        self.first_violation = None

    def update(self, tick, trains):
        for i, train in enumerate(trains):
            if self.arrivals[i] is None and train["state"] == "DONE":
                self.arrivals[i] = tick
        for j, (i, row, col, start, end, duration) in enumerate(self.contract["station_calls"]):
            train = trains[i]
            stopped = (start <= tick <= end and train["state"] == "STOPPED"
                       and train["position"][:2] == [row, col])
            self.streak[j] = self.streak[j] + 1 if stopped else 0
            self.longest[j] = max(self.longest[j], self.streak[j])
        if self.first_violation is None:
            occupied = {tuple(train["position"][:2]) for train in trains if train["position"]}
            for row, col, start, end in self.contract["closures"]:
                if start <= tick <= end and (row, col) in occupied:
                    self.first_violation = [row, col, tick]
                    break

    def evidence(self):
        return {"arrival_ticks": self.arrivals.copy(), "longest_stops": self.longest.copy(),
                "first_closure_violation": self.first_violation}


def efficiency(contract, evidence):
    """Report partial dispatch outcomes without giving credit for missed service."""
    arrivals = evidence["arrival_ticks"]
    due = contract["due_ticks"]
    n = contract["train_count"]
    if len(due) != n or len(arrivals) != n:
        raise ValueError("Missing due time or train record")
    delays = [t - d for t, d in zip(arrivals, due) if t is not None]
    return {"completion_rate": len(delays) / n,
            "on_time_rate": sum(delta <= 0 for delta in delays) / n,
            "total_delay": sum(max(0, delta) for delta in delays)}


def met(contract, evidence):
    arrivals = evidence["arrival_ticks"]
    longest = evidence["longest_stops"]
    if len(arrivals) != contract["train_count"] or len(longest) != len(contract["station_calls"]):
        raise ValueError("Missing train or station record")
    if "due_ticks" in contract and efficiency(contract, evidence)["total_delay"] > contract["max_total_delay"]:
        return False
    windows = contract["arrival_windows"]
    return (evidence["first_closure_violation"] is None
            and all(t is not None and lo <= t <= hi for t, (lo, hi) in zip(arrivals, windows))
            and all(t >= call[-1] for t, call in zip(longest, contract["station_calls"]))
            and all(lo <= arrivals[j] - arrivals[i] <= hi for i, j, lo, hi in contract["arrival_gaps"]))
