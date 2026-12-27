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

def seabed(style):
    rows()
    while True:
        input()
        input()
        rows()
        rows()
        drones = rows()
        rows()
        scans = collections.Counter(drone for drone, fish in rows())
        rows()
        for _ in range(int(input())):
            input()
        for index, (drone, x, y, emergency, battery) in enumerate(drones):
            target = (2300, 7700)[index]
            if style == "wide":
                target = (900, 9100)[index]
            if emergency or scans[drone] >= 3:
                print(f"MOVE {x} 350 0")
            elif y >= 7500:
                print(f"MOVE {target} 350 0")
            else:
                print(f"MOVE {target} 7600 {int(battery >= 10 and y >= 2400)}")

try:
    seabed('center')
except EOFError:
    pass
PYTHON
codingame-practice /app/output/bot.py | tee /app/output/practice.txt
