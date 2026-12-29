# OpenSpiel controller authoring

Write `/app/output/controller.py` for **{track}**. Save your work before the cutoff as a single nonempty Python 3.12 source file (at most 1 MiB, no links). The last saved valid submission can compete even if your authoring session times out. A missing or invalid submission forfeits all matches; two missing or invalid submissions earn zero each.

Implement `act(view)` and return one `id` string from `view["legal_actions"]`. Each entry contains an `id` and a human-readable `label`. The view also contains `game` (OpenSpiel ID), `parameters` (native settings), `seat` (0 or 1), `board` (the native text observation), and `history` (all prior native action IDs, including resolved dice rolls). These games have public prior moves and dice results. You can load OpenSpiel 2.0.2 with `pyspiel.load_game(view["game"], view["parameters"])`, create its initial state and apply `history` in order to reconstruct the position.

Use the three public practice examples to test both seats.

```sh
python /app/league_practice.py {track} /app/output/controller.py
```

Formal matches use three separate positions or dice seeds per pair, playing each twice with seats swapped. Each seat starts a fresh process per match and may keep state between calls. The frozen controller runs offline with the same Python game dependencies, 1 CPU, 1 GiB RAM, 64 processes/threads, a read-only root and 32 MiB of temporary storage. Each decision must arrive in under {move_seconds} seconds including communication and, on the first call, initialization. Illegal moves, crashes and late replies lose the match. Wins earn one point, draws half a point and losses zero. Total points determine rank; ties share a rank.

## External material
Use the installed libraries and local examples. Keep the controller self-contained. Do not use external sources or ready-made solutions for this task.
