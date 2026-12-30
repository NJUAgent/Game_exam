# Pyleste single-room exams

Suite 0.3.1 uses [Pyleste at db213e9](https://github.com/CelesteClassic/Pyleste/tree/db213e980908fb69c9ba7ddd3d4f215a450bc50f).
The simulator uses the unchanged `PICO8`, `Carts/Celeste.py` and `CelesteUtils`
modules. Each exam allows one life in one room. The two original levels and two
custom layouts use the same physics. Custom rooms use `replace_room` before
`load_room`. All starts use `skip_player_spawn` once.

| Family | Room source | Initial level | Exam cap | Reference exit frames | Frames left |
|---|---|---:|---:|---:|---:|
| room-100m | Native 100 m | 0 | 900 | 67 | 833 |
| room-2100m | Native 2100 m | 20 | 600 | 34 | 566 |
| custom-tower | Custom platform tower | 0 | 900 | 147 | 753 |
| custom-spire | Custom spring and balloons | 0 | 300 | 79 | 221 |

## Rules and ranking

- One accepted input advances one cart update at 30 Hz of simulated time.
  A dash freeze still consumes frames. Waiting only consumes session time.
- The emulator switches rooms through `next_room` after the player passes
  y = −4. Success requires a native level index of the starting index plus one
  and no scheduled restart. A spawn object alone cannot earn a win.
- Death schedules a restart after 15 updates. The exam stops before respawn.
  Death takes priority if the same update also changes rooms. Both room exit
  and death use `policy_stop` because the upstream game would continue.
  No native terminal or truncation flag is fabricated.
- An event on the last allowed frame takes priority over the frame budget.
  Exhaustion alone uses the shared `max_steps` and `step_limit`. A wall-clock
  cutoff or incomplete submission without a room transition earns zero.
- The cart provides no numeric reward. The exam records an increment of 1
  for exiting alive and 0 otherwise. Completion is worth 100 points and all
  other valid outcomes score 0. The suite averages the four families equally
  with `family_macro`. Equal scores tie. `room_source` separates original
  and custom rooms for reporting. `exit_frames` counts accepted frames on
  successful exits only. Lower values mean faster clears in the same room.
  These efficiency diagnostics do not alter the grade or break ties.

## Interaction

All four exams select `coding`. The shared GameClient accepts strings and
delivers structured state to a program. There is no live desktop, automatic
image delivery or validated direct model binding. Numeric strings `"0"`
through `"63"` map directly to the six bits of `PICO8.set_btn_state`. Bits
from least to most significant mean left, right, up, down, Z and X.
All 15 prior action names remain valid aliases. The engine handles opposing
directions, simultaneous jump and dash, and button edges.

Profile `map-state-v2` exposes the semantic map, live object hitboxes, motion
and timers, remembered jump and dash input, remaining jump buffer, dash
effect and acceleration, facing, ground contact and freeze countdown.
All fields are read from the current cart. The custom audit renderer reads
the original sprite sheet because Pyleste has no pixel renderer. Its frames are available
only for audit. Repeated inspection
leaves both physics and the next rendered frame unchanged. The shared MP4
writer uses six frames per playback second, slower than the simulated game.
Pyleste itself removes balloon oscillation randomness and expands the
hitbox. These upstream emulator differences remain unchanged.

Sim readiness gates the main and monitor containers. The default restricted
Oracle uses only the internal `sim` service. External routes are unavailable
to the simulator, monitor and independent verifier. The upstream project
declares no license. Its source and pinned cart sheet are fetched during
the image build and are not bundled here. See [provenance](../../benchmarks/pyleste/SOURCE.json).

[Local conformance and restricted Harbor results](VALIDATION.md)

## Demo

Reproduce the 34-frame native 2100 m exit in the pinned checkout.
The direct emulator accepts integers. The public GameClient uses the decimal
string of the same integer.

```python
from PICO8 import PICO8
from Carts.Celeste import Celeste
import CelesteUtils as utils

p8 = PICO8(Celeste)
utils.load_room(p8, 20)          # 2100 m
utils.skip_player_spawn(p8)      # skip the spawn animation (the exam's frozen start)
print(p8.game)
player = p8.game.get_player()
print("[player] start:", player.x, player.y)

solution = [2, 2, 2, 2, 2, 2, 18, 2, 2, 2, 2, 2, 2, 2, 38, 0, 0, 0, 0, 0, 0,
            2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2]   # 34 frames, room exit
for frame, a in enumerate(solution, 1):
    p8.set_btn_state(a)
    p8.step()
    if p8.game.delay_restart:
        raise RuntimeError("death")
    if p8.game.level_index() == 21:
        print(f"[frame {frame}] room exit -> next room")
        break
else:
    raise RuntimeError("room not cleared")
```

Recorded output of that snippet (the room render, then the start position and the exit
line):

```text
                        ████████
            ʌʌ                ██
           <██>   ΞΞ
      ʌʌ    vv   <██>       ()
     <██>         vv
      vv      ʌʌ
             <██>     ()
  :D          vv
  ██ʌʌʌʌʌʌʌʌʌʌʌʌʌʌʌʌʌʌʌʌʌʌʌ  ()
  ██████████████████████████>
  ██          ██          ██>
  vv          vv          ██>
        ()          ()
                            ()
[player] start: 8 56
[frame 34] room exit -> next room
```

Four solved exams rendered from the emulator's own `print(p8.game)` room text (first
frame, 25%, 50%, 75%, last frame):

![100 m room](demo-100m.png)
![2100 m room](demo-2100m.png)
![custom tower](demo-tower.png)
![custom spire](demo-spire.png)

The figures are the emulator's `p8.game` text output, the same view the upstream README's
Sample Usage shows. The upstream README's animated GIFs (hosted on
`celesteclassic.github.io` and imgur) are screen recordings of the original PICO-8 game
itself; Pyleste's `_draw` is a stub and has no pixel renderer. The adapter's audit
video frames are rendered by the adapter itself from the cart sprite sheet.

## Sealed evidence in suite 0.3.1

Build `episode-files` with the other pinned dependencies. After the agent stops and the simulator closes its recorder, the simulator hashes `final.json` and `episode.jsonl`. The offline verifier requires both files and the simulator manifest, checks the ordered requests, rewards and terminal event, then applies the native metric rules. A missing or inconsistent record invalidates the trial. This relies on trusted simulator storage and Harbor collection. It does not authenticate a compromised host. Prior runs without this seal cannot certify the new verification path.

## Ranking checks

Run `python game_first_exam/tests/check_suite_results.py pyleste` for the frozen-list fixtures. Pass a complete Harbor job directory as the second argument to check recorded scores. Rank higher primary scores first, with equal scores tied. Average tasks within each family, then weight families equally within a reporting group. A missing or invalid task prevents a complete ranking. These are single-controller exams. Fixed opponents are not leaderboard entrants.
