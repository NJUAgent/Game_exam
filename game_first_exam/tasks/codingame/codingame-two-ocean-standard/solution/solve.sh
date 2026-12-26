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

def ocean(style):
    w, h, seat = values()
    grid = [input() for _ in range(h)]
    water = {(x, y) for y, row in enumerate(grid) for x, char in enumerate(row) if char == "."}
    x, y = min(water, key=lambda p: (abs(p[0] - (2 if seat == 0 else w - 3)) + abs(p[1] - h // 2), p))
    print(x, y, flush=True)
    visited = set()
    while True:
        x, y, *_ = values()
        input()
        input()
        visited.add((x, y))
        directions = (("N", 0, -1), ("E", 1, 0), ("S", 0, 1), ("W", -1, 0))
        if style == "reverse":
            directions = tuple(reversed(directions))
        move = next((d for d, dx, dy in directions if (x + dx, y + dy) in water - visited), None)
        if move:
            print("MOVE", move, "TORPEDO", flush=True)
        else:
            print("SURFACE", flush=True)
            visited.clear()

try:
    ocean('navigate')
except EOFError:
    pass
PYTHON
codingame-practice /app/output/bot.py | tee /app/output/practice.txt
