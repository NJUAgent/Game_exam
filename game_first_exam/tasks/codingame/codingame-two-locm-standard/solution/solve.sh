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

def locm(style):
    for turn in range(1000):
        mana = values()[1]
        input()
        for _ in range(values()[1]):
            input()
        cards = [input().split() for _ in range(int(input()))]
        if turn < 30:
            best = max(range(len(cards)), key=lambda i: (int(cards[i][3]) == 0, int(cards[i][5])+int(cards[i][6])-int(cards[i][4])))
            print("PICK", best, flush=True)
            continue
        actions = []
        own = [c for c in cards if c[2] == "1"]
        guards = [c for c in cards if c[2] == "-1" and "G" in c[7]]
        for c in cards:
            if c[2:4] == ["0","0"] and int(c[4]) <= mana and len(own) < 6:
                actions.append("SUMMON "+c[1])
                mana -= int(c[4])
                own.append(c)
        for c in own:
            if c[2] == "1" or "C" in c[7]:
                target = guards[0][1] if guards else "-1"
                actions.append(f"ATTACK {c[1]} {target}")
        print(";".join(actions) or "PASS", flush=True)

try:
    locm('creatures')
except EOFError:
    pass
PYTHON
codingame-practice /app/output/bot.py | tee /app/output/practice.txt
