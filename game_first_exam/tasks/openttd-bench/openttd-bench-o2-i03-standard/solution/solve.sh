#!/bin/sh
set -eu
python /app/game_client.py status
ottd state
ottd inspect towns --limit 50
