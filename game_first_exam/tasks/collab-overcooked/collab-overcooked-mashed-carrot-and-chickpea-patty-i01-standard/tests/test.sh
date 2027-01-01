#!/bin/sh
set -eu
rm -rf /logs/verifier/*
trap 'p=$(command -v python3 || command -v python); "$p" /tests/rcb_limits.py verify' EXIT   # resources, after the grader (PROTOCOL §6)
p=$(command -v python3 || command -v python); "$p" /tests/rcb_limits.py sanitize /app/output || true   # untrusted agent files (PROTOCOL H.1)
python3 /tests/episode_evidence.py verify || exit $?
exec 2>/logs/verifier/grader-stderr.txt
# Harbor 0.31 shares an internal, gateway-isolated namespace with its policy
# sidecar. game_offline verifies the network and peers outside the container.
# Reject a routed interface even when the verifier policy says no-network.
python3 - <<'PY'
from pathlib import Path

net = Path("/proc/net")
if len(list(Path("/sys/class/net").iterdir())) > 2:
    raise SystemExit("Unexpected verifier interfaces")
for line in (net / "route").read_text().splitlines()[1:]:
    interface, destination, gateway, *_ = line.split()
    if interface != "lo" and (int(destination, 16) == 0 or int(gateway, 16) != 0):
        raise SystemExit("Unexpected verifier IPv4 route")
ipv6 = net / "ipv6_route"
if ipv6.exists() and any(row.split()[-1] != "lo" for row in ipv6.read_text().splitlines()):
    raise SystemExit("Unexpected verifier IPv6 route")
PY
test ! -e /solution || { echo "Unexpected verifier path /solution" >&2; exit 1; }
test ! -e /status || { echo "Unexpected verifier path /status" >&2; exit 1; }
test ! -e /role || { echo "Unexpected verifier path /role" >&2; exit 1; }
test ! -e /run/secrets/model_key || { echo "Unexpected verifier path /run/secrets/model_key" >&2; exit 1; }
test ! -e /var/run/docker.sock || { echo "Unexpected verifier path /var/run/docker.sock" >&2; exit 1; }
cd /bench/src
python /tests/verify.py
