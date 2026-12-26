"""Gate-bounded high-water mark in nominal millimetres. No nearest-XZ shortcuts."""

import bisect
import math


def xyz(v):
    return v["x"], v["y"], v["z"]


class Progress:
    def __init__(self, road):
        self.gates = [{"s": 0.0, "spawn": 0.0}] + road["gates"] + [{"s": road["line"]}]
        self.points = road["points"] + [
            dict(p, s=road["total"] + p["s"]) for p in road["points"] if p["s"] < 14
        ]
        self.coords = [p["s"] for p in self.points]
        self.best = self.k = self.offset = self.anchor = self.air = 0
        self.total = round(road["line"] * 1000)

    def update(self, row):
        k = row["passed"]
        if row["ms"] is not None:
            self.best = self.total
            return
        if k != self.k or row["respawn"]:
            self.k = k
            gate = self.gates[k]
            self.anchor = gate["spawn"] if row["respawn"] else gate["s"]
            self.offset = self.anchor - gate["s"]
            self.best = max(self.best, round(gate["s"] * 1000))
            self.air = 0
            return
        if not row["contact"]:
            self.air = min(300, self.air + 1)
            return
        pos = xyz(row["state"]["position"])
        v = xyz(row["state"]["velocity"])
        reach = 1.0 + (1 + self.air) * min(1.5, math.hypot(*v) * 0.018 + 0.02)
        self.air = 0
        lo = max(self.gates[k]["s"], self.anchor - 4)
        hi = min(self.gates[k + 1]["s"], self.anchor + reach)
        start = max(0, bisect.bisect_left(self.coords, lo) - 1)
        end = min(len(self.points) - 1, bisect.bisect_right(self.coords, hi))
        candidates = []
        for j in range(start, end):
            a, b = self.points[j], self.points[j + 1]
            if a["gap"]:
                continue
            u = [l - r for l, r in zip(b["c"], a["c"])]
            d = [l - r for l, r in zip(pos, a["c"])]
            t = sum(l * r for l, r in zip(u, d)) / max(1e-9, sum(l * l for l in u))
            if not -0.05 <= t <= 1.05:
                continue
            s = a["s"] + max(0, min(1, t)) * (b["s"] - a["s"])
            if not lo <= s <= hi:
                continue
            error = [l - t * r for l, r in zip(d, u)]
            side = [l - r for l, r in zip(a["l"], a["r"])]
            lateral = sum(l * r for l, r in zip(error, side)) / math.hypot(*side)
            dist = math.hypot(*error)
            outside = abs(lateral) > a["w"] + 0.3 or dist * dist - lateral * lateral > 5
            if outside and (
                not a["wall"] or min(math.dist(pos, p) for p in a["wall"]) > 3.5
            ):
                continue
            candidates.append((dist, s, sum(l * r for l, r in zip(u, v))))
        if not candidates:
            return
        distance, s, direction = min(candidates)
        if any(abs(at - s) > 4 and err < distance + 0.5 for err, at, _ in candidates):
            return
        self.anchor = s
        if direction > 0:
            self.best = max(
                self.best,
                min(
                    round(1000 * (s - self.offset)),
                    round(1000 * self.gates[k + 1]["s"]) - 1,
                ),
            )
