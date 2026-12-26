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

def snakebyte(style):
    input()
    width, height = int(input()), int(input())
    walls = {(x, y) for y in range(height) for x, tile in enumerate(input()) if tile == "#"}
    count = int(input())
    mine = [int(input()) for _ in range(count)]
    for _ in range(count):
        input()
    while True:
        food = [tuple(values()) for _ in range(int(input()))]
        snakes = {}
        for _ in range(int(input())):
            bird, body = input().split()
            snakes[int(bird)] = [tuple(map(int, p.split(","))) for p in body.split(":")]
        blocked = walls | {p for body in snakes.values() for p in body[:-1]}
        commands = []
        for bird in mine:
            if bird not in snakes:
                continue
            x, y = snakes[bird][0]
            choices = []
            for dx, dy, name in ((0,-1,"UP"),(-1,0,"LEFT"),(1,0,"RIGHT"),(0,1,"DOWN")):
                pos = x+dx, y+dy
                if pos in blocked or pos in snakes[bird][1:2] or not (0 <= pos[0] < width and 0 <= pos[1] < height):
                    continue
                dist = min((abs(a-pos[0])+abs(b-pos[1]) for a,b in food),default=0)
                choices.append((dist,name,pos))
            if choices:
                _,name,pos = min(choices)
                blocked.add(pos)
                commands.append(f"{bird} {name}")
        print(";".join(commands) or "WAIT", flush=True)

try:
    snakebyte('forage')
except EOFError:
    pass
PYTHON
codingame-practice /app/output/bot.py | tee /app/output/practice.txt
