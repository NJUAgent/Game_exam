# FightingICE Arena

Write a GARNET controller that wins tournament matches against other
submitted controllers. Save `/app/output/controller.py` with an `AI` class
that can be instantiated without arguments. Put helper files in
`/app/output/`. Use at most 1,024 regular files totaling 64 MiB, no links.

All rounds use GARNET on both sides, start with 400 HP per fighter, and
last at most 3,600 frames. Higher remaining HP wins the round.

## Stage 1 — Programming and coach practice

During the authoring session, write a working controller
early, test it against a coach, submit that version, and keep improving it
using the practice results. You can choose any coach and try either side.

```bash
python /app/arena_client.py time
python /app/arena_client.py spar 1
python /app/arena_client.py submit 1
python /app/arena_client.py spar 2 --side p2
python /app/arena_client.py spar 3
```

`spar LEVEL` copies your current code and plays one practice round as P1
by default. It returns a `practice_id`, the outcome, both fighters'
remaining HP, and elapsed frames. Level 1 approaches and attacks; level 2
also guards and reacts to distance; level 3 is MctsAi23i. Run requests
one at a time. A round must finish before the deadline. Runtime failures return a diagnostic
you can use to fix the code and retry.

Use the returned `practice_id` with `submit PRACTICE_ID` to select exactly
the code used in that completed round. Submit again to replace your entry.
Check the clock between experiments. At the deadline or when the session
ends, the evaluator seals your last accepted submission.

`time` reports `remaining_seconds` and `accepted_practice_id`. Check it
after a lost reply. Edits alone do not update a submission.

## Stage 2 — Offline tournament

The evaluator runs your sealed code offline against the other sealed
submissions. Each pair plays twice, once in each starting position, with
three rounds per match. The player who wins more rounds wins the match.
A match win earns three points, a draw earns one, and a loss earns zero.
The leaderboard uses tournament results and breaks points ties by net
round wins and then total remaining-HP difference. Exact ties share rank.
Disconnects, invalid keys, a communication timeout (1 second), nonzero
exit or failure to exit within 5 seconds after play forfeit the match.
The other player earns three points; a double forfeit gives both zero.
Forfeited matches add nothing to either tiebreaker.

## Controller interface

The worker provides Python, the standard library, `pyftg` 2.3, and
`Motion.csv` and `gSetting.txt` under `/app/moves/GARNET/`. Each match
starts a fresh offline worker with 1 CPU, 1 GiB RAM, 128 processes/threads,
read-only code in `/submission` and writable `/tmp`.

- `initialize(game_data, player_number)` tells you your side (`True` for P1).
- `get_information(frame_data, is_control)` receives the engine's delayed
  `FrameData` (oldest of a 15-frame queue) and **current** control flag.
  Check `frame_data.empty_flag` at round start.
  Use `frame_data.get_character(player_number)` for your fighter.
- `processing()` chooses your action and `input()` returns a `pyftg.Key`.
  `pyftg.CommandCenter` can translate commands into key sequences.
- Implement `round_end(round_result)`, `game_end()` and `close()` for lifecycle
  callbacks. The real-time engine targets 60 FPS. Slow computation can
  skip frames and round notifications; check the round in FrameData too.

In practice and tournament matches, these structured callbacks are the
worker's only source of live observations.

## External material
Develop your own controller using the supplied tools and game data.
