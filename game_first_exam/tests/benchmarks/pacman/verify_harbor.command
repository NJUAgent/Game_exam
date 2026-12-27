#!/bin/bash
set -euo pipefail

repo="$(cd "$(dirname "$0")/../../../.." && pwd)"
base="$(cd "$repo/../Game_exam-main" && pwd)"
export PATH="$base/.venv/bin:/Applications/Docker.app/Contents/Resources/bin:$PATH"
export DOCKER_HOST="unix://$HOME/.docker/run/docker.sock"
export EFE_ROOT="$repo"
cd "$repo"

docker info --format 'Docker server: {{.ServerVersion}}'
python scripts/files_image.py build pacman-files
harbor run --game-suite pacman --standard --family seed-42 -c configs/harbor/oracle.json \
  --jobs-dir "$PWD/jobs" --job-name pacman-clear -y
python ci_checks/check-pacman-result.py jobs/pacman-clear 1
python game_first_exam/tests/benchmarks/pacman/ghost_collision/run_harbor.py
python ci_checks/check-pacman-result.py jobs/pacman-failure-control 0
