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

def ants(style):
    cells = rows()
    input()
    bases = values()
    input()
    distance = {}
    queue = collections.deque((base, base, 0) for base in bases)
    while queue:
        cell, base, cost = queue.popleft()
        if cell not in distance:
            distance[cell] = (cost, base)
            queue.extend((adjacent, base, cost + 1) for adjacent in cells[cell][2:] if adjacent >= 0)
    turn = 0
    while True:
        state = [values() for _ in cells]
        targets = [index for index in distance if state[index][0] > 0]
        if not targets:
            print("WAIT")
            continue
        prefer_eggs = style == "growth" and turn < 7
        targets.sort(key=lambda i: (cells[i][0] != (1 if prefer_eggs else 2), distance[i][0], -state[i][0]))
        destination = targets[0]
        print(f"LINE {distance[destination][1]} {destination} 1")
        turn += 1

try:
    ants('crystals')
except EOFError:
    pass
PYTHON
codingame-practice /app/output/bot.py | tee /app/output/practice.txt
