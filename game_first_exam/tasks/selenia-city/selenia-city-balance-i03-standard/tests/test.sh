#!/bin/bash
rm -rf /logs/verifier/*
trap 'p=$(command -v python3 || command -v python); "$p" /tests/rcb_limits.py verify' EXIT   # resources, after the grader (PROTOCOL §6)
p=$(command -v python3 || command -v python); "$p" /tests/rcb_limits.py sanitize /app/output || true   # untrusted agent files (PROTOCOL H.1)
mkdir -p /logs/verifier
python3 /tests/grade.py 2>/logs/verifier/grade.log || exit $?
timeout -k 3s 85s python3 /tests/video.py || echo "Optional native recording unavailable" >&2
