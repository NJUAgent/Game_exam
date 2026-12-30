#!/bin/bash
rm -rf /logs/verifier/*
trap 'p=$(command -v python3 || command -v python); "$p" /tests/rcb_limits.py verify' EXIT   # resources, after the grader (PROTOCOL §6)
p=$(command -v python3 || command -v python); "$p" /tests/rcb_limits.py sanitize /app/output || true   # untrusted agent files (PROTOCOL H.1)
mkdir -p /logs/verifier
# Keep audit evidence separate from the game reward, even if collection failed.
sha256sum /data/final.json /var/rcb-monitor/summary.json /var/rcb-monitor/samples.jsonl /var/rcb-monitor/events.jsonl \
    > /logs/verifier/hsplines.sha256 || echo "Incomplete HSplines audit evidence" >&2
python3 /tests/grade.py 2>/logs/verifier/grade.log
