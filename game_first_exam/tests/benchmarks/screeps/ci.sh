#!/usr/bin/env bash
set -euo pipefail
docker build -f game_first_exam/tests/envs/screeps.Dockerfile -t game-tests:screeps .
for test in test_screeps_exam.py test_screeps_native.py; do
    docker run --rm --network none -v "$PWD:/repo:ro" game-tests:screeps python3 "game_first_exam/tests/$test"
done
