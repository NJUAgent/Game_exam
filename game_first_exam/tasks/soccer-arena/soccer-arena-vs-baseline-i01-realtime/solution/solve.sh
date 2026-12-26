#!/bin/sh
set -eu
sleep 2
printf '%s\n' 'function decide(view) { return {}; }' > /tmp/oracle-brain.js
for attempt in 1 2 3; do
    if arena-live submit /tmp/oracle-brain.js --notes "Allow the built-in tactics to play."; then
        exec arena-live wait
    fi
    sleep 6
done
echo 'No live update was accepted.' >&2
false
