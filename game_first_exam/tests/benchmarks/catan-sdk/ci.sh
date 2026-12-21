#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../../.."
bench=game_first_exam/benchmarks/catan_sdk
task=game_first_exam/tasks/catan-sdk/catan-sdk-program-i01-standard
image=$(cd "$bench" && python3 -B -c 'from instance_schema import RUNTIME_IMAGE; print(RUNTIME_IMAGE)')
if ! docker image inspect "$image" >/dev/null 2>&1; then
    python3 "$bench/engine.py"
fi
docker run --rm --pull=never --network none --cpus=2 --memory=4g --read-only \
    --tmpfs /tmp:rw,size=256m --cap-drop ALL --security-opt no-new-privileges \
    -v "$PWD/$bench:/check:ro" -v "$PWD/game_first_exam/runtime:/runtime:ro" \
    -v "$PWD/$task/tests/instance.json:/instance.json:ro" \
    -v "$PWD/game_first_exam/tests/benchmarks/catan-sdk:/test:ro" \
    --entrypoint timeout "$image" -k 10 900 python -B -u /test/native.py

docker run --rm --pull=never --network none --init --memory=2g --cpus=1 --pids-limit=64 \
    --read-only --tmpfs /scratch:rw,noexec,nosuid,nodev,size=64m,mode=0711 \
    --tmpfs /channel --tmpfs /submission --tmpfs /evidence --tmpfs /tmp:size=64m \
    -e CALLBACK_CPU=0.5 -v "$PWD/$bench:/check:ro" -v "$PWD/game_first_exam/tests/benchmarks/catan-sdk:/test:ro" \
    --entrypoint timeout "$image" -k 5 120 python -B -u /test/worker_recovery.py
