# CREATE adapter files

Files-only image for the thin CREATE adapter and its validation. Built from
`game_first_exam/benchmarks/create` with `scripts/files_image.py build create-files`,
then pinned in `FILES.json`. No upstream code is carried here: the pinned CREATE
checkout is cloned inside the sim image at build time.
