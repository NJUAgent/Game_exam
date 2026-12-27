#!/usr/bin/env bash
# Fetch only the Linux binary package. No host install or npm lifecycle scripts.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
version="$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["agents"][0]["kwargs"]["version"])' \
    "$here/../../../configs/harbor/claude-deepseek.json")"
case "$(docker version --format '{{.Server.Arch}}')" in
    arm64) cpu=arm64 ;;
    amd64) cpu=x64 ;;
    *) echo "Unsupported Docker architecture" >&2; exit 1 ;;
esac
context="$(mktemp -d)"
trap 'rm -rf "$context"' EXIT
cd "$context"
archive="$(npm pack --registry=https://registry.npmjs.org --ignore-scripts --quiet \
    "@anthropic-ai/claude-code-linux-$cpu@$version")"
tar -xOf "$archive" package/claude > claude
rm "$archive"
docker build --network=none -f "$here/Dockerfile" -t "game-exam/claude-code:$version" .
