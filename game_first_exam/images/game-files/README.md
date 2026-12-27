# game-files

Files-only image. Build locally with `python scripts/files_image.py build game-files`. The pinned image is not published by this local integration.

Version 0.7.2 stores private exactly-once response snapshots as compressed in-process bytes. HTTP observations, actions, request IDs, original cached responses, rewards and ending rules are unchanged. This prevents large native RGB arrays from retaining megabytes of Python list objects per action. Cached bytes are produced only by the trusted simulator and are never accepted from external input.
