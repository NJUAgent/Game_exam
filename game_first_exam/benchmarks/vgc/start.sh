#!/bin/bash
set -eu
cd /srv/pokemon-showdown
node pokemon-showdown start 7200 --no-security --skip-build &
server=$!
for i in {1..120}; do
    kill -0 "$server"
    if (echo > /dev/tcp/127.0.0.1/7200) 2>/dev/null; then
        cd /srv
        exec python3 /srv/server.py
    fi
    sleep 0.5
done
echo 'Showdown did not become ready on loopback' >&2
exit 1
