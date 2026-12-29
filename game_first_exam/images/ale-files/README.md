# ALE files-only image

`FILES.json` pins the shared ALE adapter, schema, metric checks and dependency lock
along with each game's entry points. `scripts/files_image.py build ale-files`
assembles the image locally. Simulator builds install the pinned dependencies from
PyPI. Only the simulator and native test environments install `ale-py`.
