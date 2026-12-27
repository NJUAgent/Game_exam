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

def bender(style):
    width,height = values()
    grid = [input() for _ in range(height)]
    start, goal = tuple(values()),tuple(values())
    switches, gates, mask = {}, {}, 0
    for i in range(int(input())):
        x,y,a,b,on = values()
        switches[x,y] = 1 << i
        gates[a,b] = 1 << i
        mask |= on << i
    queue = collections.deque([(start,mask,"")])
    seen = {(start,mask)}
    while queue:
        (x,y),mask,path = queue.popleft()
        if (x,y) == goal:
            print(path,flush=True)
            return
        for dx,dy,ch in ((0,-1,"U"),(0,1,"D"),(-1,0,"L"),(1,0,"R")):
            a,b = pos = x+dx,y+dy
            if not (0 <= a < width and 0 <= b < height) or grid[b][a] != "." or (gates.get(pos,0) & mask):
                continue
            state = pos, mask ^ switches.get(pos,0)
            if state not in seen:
                seen.add(state)
                queue.append((*state,path+ch))
    print("U",flush=True)

try:
    bender('path')
except EOFError:
    pass
PYTHON
codingame-practice /app/output/bot.py | tee /app/output/practice.txt
