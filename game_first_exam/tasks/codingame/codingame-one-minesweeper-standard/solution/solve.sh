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

def minesweeper(_style):
    while True:
        board = [input().split() for _ in range(16)]
        hidden = {(x, y) for y, row in enumerate(board) for x, cell in enumerate(row) if cell == "?"}
        clues = []
        for y, row in enumerate(board):
            for x, cell in enumerate(row):
                if cell.isdigit():
                    neighbors = {(nx, ny) for nx in range(x - 1, x + 2) for ny in range(y - 1, y + 2)}
                    clues.append((int(cell), hidden & neighbors))
        mines = set()
        for _ in range(2):
            for count, cells in clues:
                if len(cells) == count:
                    mines.update(cells)
        risk = {cell: (99 - len(mines)) / max(1, len(hidden - mines)) for cell in hidden - mines}
        for count, cells in clues:
            unknown = cells - mines
            if not unknown:
                continue
            remaining = count - len(cells & mines)
            for cell in unknown:
                if remaining == 0:
                    risk[cell] = 0
                elif risk[cell] > 0:
                    risk[cell] = max(risk[cell], remaining / len(unknown))
        x, y = min(risk, key=lambda c: (risk[c], abs(c[0] - 14) + abs(c[1] - 7), c))
        print(x, y, flush=True)

try:
    minesweeper('deduce')
except EOFError:
    pass
PYTHON
codingame-practice /app/output/bot.py | tee /app/output/practice.txt
