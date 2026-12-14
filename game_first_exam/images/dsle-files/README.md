# DSLE adapter files

Files-only image for the thin native DSLE adapter and its validation. Built from
`game_first_exam/benchmarks/dsle` with `scripts/files_image.py build dsle-files`,
then pinned with `scripts/files_image.py pin dsle-files <digest>`. No upstream
engine code is carried: the pinned DSLE client is installed inside the sim
container from `requirements.txt`, and the game itself is never redistributed.
