# Prebuilt DeepSeek Harness tools

For Harbor's built-in DeepSeek Harness, run `python scripts/prepare_dsh_image.py --native`
from the repository root and use `-c jobs/prepared/dsh-native-prebuilt.json`.
See [native settings](../../../configs/harbor/deepseek-harness-native.json).

## ACP compatibility profile

For the ACP adapter, build once before starting any timed task:

```sh
python scripts/prepare_dsh_image.py
```

This creates a local image and `jobs/prepared/dsh-prebuilt.json`. Use the generated
file with Harbor's `-c` option. Neither the image nor the config is published.

The image contains Node 24.11.1, official `@deepseek-ai/dsh@0.2.2-rc.1`, and an ACP
Python environment with `agent-client-protocol==0.12.1`. Base images are pinned by
digest. Transitive dependencies are resolved during the first build; the resulting
image ID fixes the complete installed tree for subsequent trials.

Harbor mounts `/opt/game-exam-dsh` read-only into the agent container using its
native `environment.mounts`. No game Dockerfile or task changes are required.
The Python environment uses the existing Python 3.12 interpreter and Debian
bookworm libraries in the game main container. Check compatibility when changing
that base. Docker Engine 29.5.2 with containerd image store and Compose 5.6.0 have
been tested; image mounts are currently experimental. Compose image `subpath`
requires version 2.35.0 or newer ([Docker reference](https://docs.docker.com/reference/compose-file/services/#long-syntax-5)).

The runtime subclass only checks versions and uploads the native Harbor runner
and configuration. Missing or mismatched tools fail setup; they never trigger a
network install. API keys are supplied at runtime, and each trial has fresh DSH
session state. Never pass credentials as build arguments.

Rebuild after changing tool versions, moving to another Docker host, or removing
the image. Re-running the preparation script uses Docker's build cache. For a
local build proxy, pass `--build-arg HTTPS_PROXY=...`; do not commit machine-specific
network settings. Unsupported Docker environments can explicitly choose the
slower `configs/harbor/deepseek-harness.json` runtime-install profile instead.
