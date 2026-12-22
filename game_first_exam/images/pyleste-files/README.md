# Pyleste adapter files

Files-only image for the thin native Pyleste adapter and its validation. Built from `game_first_exam/benchmarks/pyleste` with `scripts/files_image.py build pyleste-files`, then pinned with `scripts/files_image.py pin pyleste-files <digest>`. No upstream emulator code is carried: the pinned Pyleste checkout is cloned inside the sim container, not redistributed here.
