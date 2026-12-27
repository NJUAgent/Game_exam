# Pyleste native integration

The `pyleste` suite freezes four Celeste Classic room exams on the native
[Pyleste](https://github.com/CelesteClassic/Pyleste) PICO-8 emulator at its pinned
commit (unmodified): the native 100 m room, the native 2100 m room, and two custom
16x16 maps (a seven-step platform tower and a spring-and-balloon spire). Pyleste is
a pure-Python, deterministic emulator of Celeste Classic, so the tasks run entirely
inside the standard sim container: no game files, GPU or external deployment are
needed.

## Native settings and mode differences

- The adapter is a thin wrapper over `PICO8` + `Carts/Celeste.py`: one action is
  one native 1/30 s frame; the 15 combined button states of the upstream search
  examples form the action enum.
- Observation profile `map-state-v1`: the decoded 16x16 room map (semantic
  characters), the live objects and the character state as JSON. No image
  observation is provided. The simulator writes a live audit video (`/data/replay.mp4`,
  `/data/replay.last.png`), rendered by the adapter from the cart sprite sheet; it is
  evidence, not an observation.
- A room exit through the top edge (`y < -4`) ends the episode as success; a spike
  or pit death ends it as a failure; the frame budget truncates natively.
- The native engine is deterministic, so each instance pins a real, calibrated
  `initial_state_sha256` (the adapter fingerprint of the spawn-ready state), not a
  placeholder; the calibration was replay-verified against the pinned emulator.
- Custom rooms use the upstream `replace_room` tile alphabet (`w ^ v < > b c s p .`).
- All four tasks select `coding`. The public GameClient exposes typed state and
  one button combination per call. It has no window or automatic screenshot
  channel. No direct model or CUA binding has been validated.
- Use Harbor 0.31.0 with the default restricted policy. The Oracle uses only
  `sim`. The simulation has no external route. Monitoring and independent
  verification are offline. Readiness gates the monitor and main container.
  Waiting consumes session time, never frames.
- Each single-player room awards 100 for exiting the top, including the final
  permitted frame, and 0 otherwise. The emulator supplies no numeric return.
  The adapter records 1 on exit, 0 otherwise. The suite uses the unweighted
  mean of the four family scores (`family_macro`). Equal scores tie.
- Source check at `db213e980908fb69c9ba7ddd3d4f215a450bc50f` used
  `game_first_exam/tests/native_pyleste.py` offline. Replay the direct cart
  first because the upstream implementation stores its active game in module
  globals. All four initial fingerprints, tile grids, entity positions, player
  state and exit frames matched at each input. The upstream simulator itself
  removes balloon oscillation RNG and enlarges its hitbox. This comparison
  targets that emulator, not the original console game.

## Exam matrix

| Task | Family | Room | Objective | Frame budget |
|---|---|---|---|---|
| pyleste-room-100m-i01-standard | room-100m | native 100 m (level 0) | leave through the top edge | 900 frames (30 s) |
| pyleste-room-2100m-i01-standard | room-2100m | native 2100 m (level 20) | leave through the top edge | 600 frames (20 s) |
| pyleste-custom-tower-i01-standard | custom-tower | custom platform tower | leave through the top edge | 900 frames (30 s) |
| pyleste-custom-spire-i01-standard | custom-spire | custom spring-and-balloon spire | leave through the top edge | 300 frames (10 s) |

Replay-verified solutions used for calibration: 100 m room 67 frames, 2100 m room
34 frames, custom tower 147 frames, custom spire 79 frames; a spike death is detected
in 10 frames. All four tasks ship that replay under `solution/`
(`oracle = full`).

## Calibration and provenance

- The frame budgets follow the exam design (suggested, not from the upstream paper)
  and the custom rooms were verified with offline controllers, not with a full
  search; recalibrate budgets if stricter thresholds are wanted.
- The pinned `pillow==10.4.0` matches the sim image requirements; update
  `ENGINE_VERSIONS` together with the image pin when the dependency moves.
- Upstream Pyleste declares no license file; the simulator is fetched at the pinned
  commit during the image build and is not redistributed in this repository. The audit
  video's sprite sheet is fetched from the public Celeste Classic cart at image build
  (sha256 pinned) and is not redistributed either.

## Coding-agent interface audit

| Boundary | Native behavior / public evaluation behavior |
|---|---|
| Environment | Pyleste (PICO8 + Celeste cart) at the pinned commit; emulator unmodified |
| Initialization | Frozen room (native level id or custom map), frame budget and spawn point |
| Observation | Room map, live objects and character state as JSON (`map-state-v1`) |
| Action | 15-name enum of combined PICO-8 button states |
| Feedback | observe/step return observation, step, done, steps_remaining, time_left_s |
| Score | completion_score 100/0; success only on a native room exit through the top edge |
| Ending | Native room exit (success) / death (failure) / native frame budget; wall-clock seals the episode |

## Demo

The upstream README's demo runs on the pinned emulator exactly as it does there: load a
room, print its ASCII render with `print(p8.game)` and replay inputs. The 2100 m exam's
34-frame calibration solution, run from a clone of
[CelesteClassic/Pyleste](https://github.com/CelesteClassic/Pyleste) at commit
`db213e980908fb69c9ba7ddd3d4f215a450bc50f`:

```python
from PICO8 import PICO8
from Carts.Celeste import Celeste
import CelesteUtils as utils

p8 = PICO8(Celeste)
utils.load_room(p8, 20)          # 2100 m
utils.skip_player_spawn(p8)      # skip the spawn animation (the exam's frozen start)
print(p8.game)                   # the room, ASCII-rendered

solution = [2, 2, 2, 2, 2, 2, 18, 2, 2, 2, 2, 2, 2, 2, 38, 0, 0, 0, 0, 0, 0,
            2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2]   # 34 frames, room exit
for a in solution:
    p8.set_btn_state(a)
    p8.step()
    p = p8.game.get_player()
    if p is None or type(p).__name__ == "player_spawn":
        print("room exit -> next room's spawn")
        break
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
[frame 34] room exit -> next room's spawn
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

[Isolated Harbor run and regrade results](VALIDATION.md)
