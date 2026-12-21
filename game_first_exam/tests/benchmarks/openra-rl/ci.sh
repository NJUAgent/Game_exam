#!/usr/bin/env bash
# Run with the pinned real engine. No model, agent credentials or external game service.
set -euo pipefail
cd "$(dirname "$0")/../../../.."
bench=game_first_exam/benchmarks/openra_rl
image=$(cd "$bench" && python3 -B -c 'from instance_schema import RUNTIME_IMAGE; print(RUNTIME_IMAGE)')
if ! docker image inspect "$image" >/dev/null 2>&1; then
    python3 "$bench/engine.py"
fi
# Check both SDK installations in a disposable container without touching the native engine.
docker run --rm --pull=never --network none -i -v "$PWD/$bench:/check:ro" \
    --entrypoint python "$image" -B - <<'PY'
from pathlib import Path
import runpy
import sysconfig

runpy.run_path("/check/prepare_sdk.py", run_name="__main__")
for root in (Path("/app"), Path(sysconfig.get_path("purelib"))):
    package = root / "openra_env"
    assert not runpy.run_path(str(package / "opponent_intel.py"))["AI_PROFILES"]
    assert not list((package / "__pycache__").glob("opponent_intel.*.pyc"))
    assert not (package / "prompts/default.txt").read_bytes()
    assert not (package / "prompts/default_prompts.yaml").read_bytes()
from openra_env.models import OpenRAAction
assert not OpenRAAction(commands=[]).commands
PY

docker run --rm --pull=never --network none --cpus=2 --memory=4g --cap-drop ALL \
    --security-opt no-new-privileges -v "$PWD/$bench:/check:ro" \
    -v "$PWD/game_first_exam/runtime:/runtime:ro" \
    -v "$PWD/game_first_exam/tests/benchmarks/openra-rl:/test:ro" \
    --entrypoint timeout "$image" -k 10 600 python -B -u /test/native.py
