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

def kitchen(style):
    for _ in range(int(input())):
        input()
    grid = [input() for _ in range(7)]
    stations = {kind: (x, y) for y, row in enumerate(grid) for x, kind in enumerate(row)
                if kind in "DBIW"}
    while True:
        input()
        _, _, item = input().split()
        input()
        for _ in range(int(input())):
            input()
        input()
        orders = [input().split()[0] for _ in range(int(input()))]
        if style == "wait":
            print("WAIT", flush=True)
            continue
        basic = [order for order in orders if set(order.split("-")) <= {"DISH", "BLUEBERRIES", "ICE_CREAM"}]
        dish = set(item.split("-"))
        target = next((order for order in basic if dish <= set(order.split("-"))), None)
        if item == "NONE":
            station = "D"
        elif target is None:
            print("WAIT", flush=True)
            continue
        else:
            missing = set(target.split("-")) - dish
            station = "B" if "BLUEBERRIES" in missing else ("I" if "ICE_CREAM" in missing else "W")
        print("USE", *stations[station], flush=True)

try:
    kitchen('helper')
except EOFError:
    pass
PYTHON
codingame-practice /app/output/bot.py | tee /app/output/practice.txt
