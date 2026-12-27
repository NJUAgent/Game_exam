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

def potions(style):
    while True:
        actions = [input().split() for _ in range(int(input()))]
        inventory = values()[:4]
        input()
        def allowed(action):
            new = [v + int(d) for v, d in zip(inventory, action[2:6])]
            return min(new) >= 0 and sum(new) <= 10
        brew = [a for a in actions if a[1] == "BREW" and allowed(a)]
        cast = [a for a in actions if a[1] == "CAST" and int(a[9]) and allowed(a)]
        if brew:
            print("BREW", max(brew, key=lambda a: int(a[6]))[0], flush=True)
        elif style != "wait" and cast:
            print("CAST", max(cast, key=lambda a: sum((i + 1) * int(d) for i, d in enumerate(a[2:6])))[0], flush=True)
        elif any(a[1] == "CAST" and not int(a[9]) for a in actions):
            print("REST", flush=True)
        else:
            print("WAIT", flush=True)

try:
    potions('greedy')
except EOFError:
    pass
PYTHON
codingame-practice /app/output/bot.py | tee /app/output/practice.txt
