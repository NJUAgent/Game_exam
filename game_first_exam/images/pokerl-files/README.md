# PokeRL adapter files

Files-only image for the thin native PokeRL adapter and its validation. Built from
`game_first_exam/benchmarks/pokerl` with `scripts/files_image.py build
pokerl-files`, then pinned with `scripts/files_image.py pin pokerl-files <digest>`.
The task Dockerfiles pin this image. The standard Harbor/prepare workflow builds it
locally from this manifest, so no GHCR publication is required for local runs. No upstream
emulator code, ROM or save states are carried here: the pinned PokeRL checkout is cloned
inside the sim container, the ROM is supplied locally, and the generated save states are
bundled in each task's `environment/sim/roms/`.
