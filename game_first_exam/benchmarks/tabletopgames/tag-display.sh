#!/bin/sh
set -eu

# Xvfb writes the display number once it is ready. Do not rely on SIGUSR1
# interrupting the shell's wait, which can race with startup in a container.
ready="$(mktemp)"
Xvfb -displayfd 3 -nolisten tcp -screen 0 1600x1200x24 3>"$ready" &
display_pid=$!
trap 'kill "$display_pid" 2>/dev/null || true; rm -f "$ready"' EXIT
for attempt in $(seq 1 50); do
    if [ -s "$ready" ]; then
        export DISPLAY=":$(cat "$ready")"
        rm "$ready"
        exec "$@"
    fi
    kill -0 "$display_pid"
    sleep 0.1
done
echo "Xvfb did not become ready" >&2
exit 1
