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

def olymbits(style):
    player = int(input())
    sports = int(input())
    direction = style.upper()
    while True:
        for _ in range(3):
            input()
        game = [input().split() for _ in range(sports)]
        if style == "hurdles":
            track, *regs = game[0]
            if track != "GAME_OVER" and int(regs[3 + player]) == 0:
                position = int(regs[player])
                direction = "UP" if "#" in track[position + 1:position + 4] else "RIGHT"
            else:
                direction = "RIGHT"
        print(direction)

try:
    olymbits('hurdles')
except EOFError:
    pass
PYTHON
codingame-practice /app/output/bot.py | tee /app/output/practice.txt
