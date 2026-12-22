# Animal-AI adapter files

Files-only image for the thin Animal-AI adapter and its validation. Built from
`game_first_exam/benchmarks/animalai` with `scripts/files_image.py build animalai-files`,
then pinned in `FILES.json`. The pinned `animalai` package and Unity binary are installed
inside the sim image at build time; no Unity binary or scenario YAML is carried here.
