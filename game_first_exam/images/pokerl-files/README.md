# PokeRL adapter files

Files-only image for the thin native PokeRL adapter and its validation. Built from
`game_first_exam/benchmarks/pokerl` with `scripts/files_image.py build
pokerl-files`, then pinned with `scripts/files_image.py pin pokerl-files <digest>`.
No upstream emulator code or ROM is carried here: the pinned PokeRL checkout is
cloned inside the sim container and the ROM is supplied by the evaluation host.
