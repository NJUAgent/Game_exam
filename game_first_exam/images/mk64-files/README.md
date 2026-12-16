# Mario Kart 64 adapter files

Files-only image for the thin gym-mupen64plus adapter and its validation. Built
from `game_first_exam/benchmarks/mk64` with `scripts/files_image.py build
mk64-files`, then pinned with `scripts/files_image.py pin mk64-files <digest>`.
No upstream emulator code or ROM is carried here: the pinned gym-mupen64plus
checkout is cloned inside the sim container and the ROM is supplied by the
evaluation host.
