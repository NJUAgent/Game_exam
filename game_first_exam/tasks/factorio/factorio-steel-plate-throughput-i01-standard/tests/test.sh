#!/bin/sh
set -eu
rm -rf /logs/verifier/*
trap 'p=$(command -v python3 || command -v python); "$p" /tests/rcb_limits.py verify' EXIT   # resources, after the grader (PROTOCOL §6)
p=$(command -v python3 || command -v python); "$p" /tests/rcb_limits.py sanitize /app/output || true   # untrusted agent files (PROTOCOL H.1)
test ! -e /channel/game.sock
test ! -e /native/fle_bridge.sock
test ! -e /tmp/fle-collect.sock
test ! -e /var/run/docker.sock
python3 /tests/episode_evidence.py verify || exit $?
/opt/fle-venv/bin/python /tests/verify.py
