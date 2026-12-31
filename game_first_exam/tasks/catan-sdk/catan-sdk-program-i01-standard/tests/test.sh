#!/bin/bash
set -euo pipefail
rm -rf /logs/verifier/*
trap 'p=$(command -v python3 || command -v python); "$p" /tests/rcb_limits.py verify' EXIT   # resources, after the grader (PROTOCOL §6)
p=$(command -v python3 || command -v python); "$p" /tests/rcb_limits.py sanitize /app/output || true   # untrusted agent files (PROTOCOL H.1)
python3 /tests/episode_evidence.py verify || exit $?
python /tests/verify.py
timeout -k 3s 360s python3 /tests/video.py || echo "Optional native recording unavailable" >&2
if [ ! -s /logs/verifier/replay.mp4 ]; then
    python /tests/render_video.py /logs/verifier/replay.mp4 || echo "Result video unavailable" >&2
fi
