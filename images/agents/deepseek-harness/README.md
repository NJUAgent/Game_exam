# DeepSeek Harness tool image

Run `python scripts/prepare_dsh_image.py` from the repository root. The Dockerfile
packages Node 24.22.3 and DSH 0.3.0-rc.4 for the built-in Harbor headless agent.
Harbor mounts the immutable tool image read-only and skips installation during a trial.
No game files, credentials or session state belong in this image.

See [preparation and offline verification](../../../docs/deepseek_harness.md).
