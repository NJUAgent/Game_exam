#!/bin/sh
set -eu
rm -rf /logs/verifier/*
trap 'p=$(command -v python3 || command -v python); "$p" /tests/rcb_limits.py verify' EXIT   # resources, after the grader (PROTOCOL §6)
p=$(command -v python3 || command -v python); "$p" /tests/rcb_limits.py sanitize /app/output || true   # untrusted agent files (PROTOCOL H.1)
python3 /tests/episode_evidence.py verify || exit $?
test "$(ls /sys/class/net)" = lo
test ! -e /solution
test ! -e /status
test ! -e /role
test ! -e /run/secrets/model_key
test ! -e /var/run/docker.sock
cd /bench/src
python /tests/verify.py
