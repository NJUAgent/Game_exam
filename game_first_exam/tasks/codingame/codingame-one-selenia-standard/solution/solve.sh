#!/bin/bash
set -euo pipefail
mkdir -p /app/output
cat > /app/output/bot.py <<'PYTHON'
import collections
import sys

def values():
    return list(map(int, input().split()))

def rows():
    return [values() for _ in range(int(input()))]

def selenia(_style):
    buildings = {}
    routes_created = set()
    while True:
        budget = int(input())
        rows()
        rows()
        for building_type, building, x, y, *types in rows():
            buildings[building] = (building_type, x, y, types[1:])
        actions = []
        for pad, (kind, px, py, passengers) in buildings.items():
            if kind or pad in routes_created or pad > 495:
                continue
            candidates = [
                ((px-x)**2 + (py-y)**2, target)
                for target, (kind, x, y, _) in buildings.items() if kind in passengers
            ]
            if not candidates:
                continue
            length, destination = min(candidates)
            cost = int(length ** .5 * 10) + 1000
            if cost <= budget:
                actions.extend([f"TUBE {pad} {destination}", f"POD {pad} {pad} {destination} {pad}"])
                routes_created.add(pad)
                budget -= cost
        print(";".join(actions) or "WAIT")

try:
    selenia('closest')
except EOFError:
    pass
PYTHON
codingame-practice /app/output/bot.py | tee /app/output/practice.txt
