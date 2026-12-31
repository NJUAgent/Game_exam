# FootsiesGym adapter files

Files-only image for the thin footsies-gym adapter and its validation. Built
from `game_first_exam/benchmarks/footsies` with `scripts/files_image.py build
footsies-files`, then pinned with `scripts/files_image.py pin footsies-files
<digest>`. No upstream code is carried here: the pinned footsies-gym package is
installed inside the sim image.
