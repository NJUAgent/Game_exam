# YGOEnv adapter files

Files-only image for the thin ygoenv adapter and its validation. Built from
`game_first_exam/benchmarks/ygoenv` with `scripts/files_image.py build
ygoenv-files`, then pinned with `scripts/files_image.py pin ygoenv-files <digest>`.
No upstream code, decks or card database are carried here: the pinned ygo-agent
checkout, the ygopro extension and the card database are fetched inside the sim
image.
