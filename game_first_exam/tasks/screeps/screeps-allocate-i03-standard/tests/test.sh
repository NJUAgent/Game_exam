#!/bin/bash
rm -rf /logs/verifier/*
trap 'p=$(command -v python3 || command -v python); "$p" /tests/rcb_limits.py verify' EXIT   # resources, after the grader (PROTOCOL §6)
p=$(command -v python3 || command -v python); "$p" /tests/rcb_limits.py sanitize /app/output || true   # untrusted agent files (PROTOCOL H.1)
python3 /tests/episode_evidence.py verify || exit $?
mkdir -p /logs/verifier
python3 /tests/grade.py 2>/logs/verifier/grade.log || exit $?
timeout -k 3s 420s python3 /tests/video.py || {
    code=$?
    printf '{"video_source":"fallback","render_error":"native viewer exited with status %s"}\n' "$code" > /logs/verifier/recording.json
    echo "Optional native recording unavailable (exit $code). See the live recording in /data." >&2
}
