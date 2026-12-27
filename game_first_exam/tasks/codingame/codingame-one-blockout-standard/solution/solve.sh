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

def blockout(_style):
    while True:
        width, height, depth, cells = input().split()
        w, h, d = map(int, (width, height, depth))
        rotations = [input().split() for _ in range(int(input()))]
        tops = [[max((y + 1 for y in range(h) if cells[x + w * (y + h * z)] == "#"), default=0)
                 for z in range(d)] for x in range(w)]
        options = []
        for ident, bw, bh, bd, voxels in rotations:
            bw, bh, bd = map(int, (bw, bh, bd))
            bottom = [(x, z, min(y for y in range(bh) if voxels[x + bw * (y + bh * z)] == "#"))
                      for x in range(bw) for z in range(bd)
                      if any(voxels[x + bw * (y + bh * z)] == "#" for y in range(bh))]
            for x in range(w - bw + 1):
                for z in range(d - bd + 1):
                    supports = [tops[x + dx][z + dz] - y for dx, dz, y in bottom]
                    floor = max(0, *supports)
                    options.append(((floor + bh, sum(floor - y for y in supports)), ident, x, z))
        _, ident, x, z = min(options)
        print(ident, x, z, flush=True)

try:
    blockout('pack')
except EOFError:
    pass
PYTHON
codingame-practice /app/output/bot.py | tee /app/output/practice.txt
