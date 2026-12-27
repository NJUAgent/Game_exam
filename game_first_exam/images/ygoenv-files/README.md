# YGOEnv adapter files

Files-only image for the thin ygoenv adapter and its validation. Built from
`game_first_exam/benchmarks/ygoenv` with `scripts/files_image.py build
ygoenv-files`, then pinned with `scripts/files_image.py pin ygoenv-files <digest>`.
The simulator compiles the pinned C++ source in a separate build stage.
Build inputs are checked in install_engine.py and build_engine.py. This files
image contains no upstream sources, binaries, card database or model weights.
