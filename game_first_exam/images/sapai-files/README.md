# SAPAI Gym adapter files

Files-only image for the thin sapai-gym adapter and its validation. Built from
`game_first_exam/benchmarks/sapai` with `scripts/files_image.py build
sapai-files`, then pinned with `scripts/files_image.py pin sapai-files <digest>`.
No upstream code is carried here: the pinned sapai and sapai-gym sources are
installed inside the sim image from their git commits.
