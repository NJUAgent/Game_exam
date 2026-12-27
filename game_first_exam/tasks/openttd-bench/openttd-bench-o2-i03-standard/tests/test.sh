#!/bin/bash
set -euo pipefail
rm -rf /logs/verifier/*
trap 'p=$(command -v python3 || command -v python); "$p" /tests/rcb_limits.py verify' EXIT   # resources, after the grader (PROTOCOL §6)
p=$(command -v python3 || command -v python); "$p" /tests/rcb_limits.py sanitize /app/output || true   # untrusted agent files (PROTOCOL H.1)
python3 /tests/episode_evidence.py verify || exit $?
python /tests/verify.py
if ! timeout -k 3s 55s python3 /tests/render_video.py; then
    python3 /tests/render_video.py --summary || echo "Optional final accounts video unavailable" >&2
fi
