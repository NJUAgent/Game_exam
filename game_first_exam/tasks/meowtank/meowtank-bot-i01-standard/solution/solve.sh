#!/bin/sh
set -eu
cd /app/kit
tank-practice play starter.cpp baseline --seed 8 --out oracle
cp /app/kit/starter.cpp /app/output/candidate.tmp
mv /app/output/candidate.tmp /app/output/bot.cpp
