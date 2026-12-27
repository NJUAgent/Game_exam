#!/bin/sh
set -eu
cd /app/kit
tank-practice play starter.cpp baseline --seed 8 --out oracle
# Keep practice evidence separate from the submission and trusted verdict.
cp replays/oracle.json replays/oracle.html /logs/agent/
cp /app/kit/starter.cpp /app/output/candidate.tmp
mv /app/output/candidate.tmp /app/output/bot.cpp
