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

def meanmax(style):
    while True:
        for _ in range(6):
            input()
        units = [input().split() for _ in range(int(input()))]
        for role in range(3):
            own = next((u for u in units if u[1:3] == [str(role), "0"]), None)
            target_type = "4" if role == 0 else ("3" if role == 1 else "0")
            targets = [u for u in units if u[1] == target_type and u[2] != "0"]
            if style == "ram" and role == 0 and not targets:
                targets = [u for u in units if u[1] == "3"]
            if own and targets:
                target = min(targets, key=lambda u: (int(u[5])-int(own[5]))**2 + (int(u[6])-int(own[6]))**2)
                print(target[5], target[6], 300)
            else:
                print("WAIT")
        sys.stdout.flush()

try:
    meanmax('collect')
except EOFError:
    pass
PYTHON
codingame-practice /app/output/bot.py | tee /app/output/practice.txt
