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

def knights(style):
    input()
    while True:
        for _ in range(11):
            input()
        moves=[input() for _ in range(int(input()))]
        print(moves[-1] if style=="last" else moves[0], flush=True)

try:
    knights('first')
except EOFError:
    pass
PYTHON
codingame-practice /app/output/bot.py | tee /app/output/practice.txt
