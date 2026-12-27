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

def poker(style):
    header=[int(input()) for _ in range(8)]
    while True:
        input()
        input()
        for _ in range(header[6]):
            input()
        input()
        input()
        for _ in range(int(input())): input()
        for _ in range(int(input())): input()
        legal=[input() for _ in range(int(input()))]
        priority=("CHECK","CALL","FOLD") if style=="call" else ("CHECK","FOLD","CALL")
        print(next((a for a in priority if a in legal),legal[0]),flush=True)

try:
    poker('call')
except EOFError:
    pass
PYTHON
codingame-practice /app/output/bot.py | tee /app/output/practice.txt
