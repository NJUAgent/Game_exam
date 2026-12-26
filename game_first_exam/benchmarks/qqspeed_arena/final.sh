#!/bin/bash
# Only the trusted renderer sees the verified numeric output after the race.
set -eu
if [ "$#" -ne 3 ]; then
    echo 'usage: bash final.sh race|verify PRIVATE_ROSTER OUTPUT_DIR' >&2
    exit 2
fi
case "$1" in race|verify) ;; *) exit 2;; esac
roster=$(realpath "$2")
mkdir -p "$3"
out=$(realpath "$3")
test -f "$roster/roster.json"
image=${ARENA_IMAGE:-game-tests:qqspeed-arena}
args=(--rm --network none --cpus 4 --memory 6g --pids-limit 384 --shm-size 512m
      --gpus "device=${QQSPEED_DEVICE:-0}" --security-opt no-new-privileges
      -e NVIDIA_DRIVER_CAPABILITIES=graphics,compute,utility -v "$roster:/roster:ro")
if [ "$1" = race ]; then
    test ! -e "$out/started"
    test ! -e "$roster/official-started"
    # Use the same image and GPU before consuming the one-shot start.
    docker run "${args[@]}" "$image" check-grid /roster
    mkdir "$roster/official-started"
fi
exec docker run "${args[@]}" -v "$out:/match" "$image" "$1" /roster /match
