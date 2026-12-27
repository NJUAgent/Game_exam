#!/bin/bash
set -euo pipefail
export HARBOR_TELEMETRY=0
cd "$(dirname "$0")/../../../.."
for venv in .venv ../Game_exam-main/.venv; do
    if [[ -x "$venv/bin/harbor" ]]; then
        export PATH="$(cd "$venv/bin" && pwd):$PATH"
        break
    fi
done
export PATH="/Applications/Docker.app/Contents/Resources/bin:$HOME/.docker/bin:$PATH"
export PYTHONPATH="$PWD/scripts${PYTHONPATH:+:$PYTHONPATH}"
test "$(harbor --version)" = "0.31.0"
docker info --format 'Docker {{.ServerVersion}}'
harbor run --game-suite hookwander --standard --for-agent-type coding --list
python3 game_first_exam/tests/benchmarks/hookwander/verify_harbor.py
