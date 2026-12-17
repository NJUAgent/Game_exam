# Mario Kart 64 Gym

Source: `https://github.com/bzier/gym-mupen64plus` at commit `61228ff1d028f0eaf7215bd4446aee6ff7883951` (unmodified `MarioKart64` environments; MIT).
Upstream README documents the Mario Kart 64 ROM expectation (MD5 `e19398a0fd1cc12df64fca7fbcaa82cc`) and the `marioKart.n64` ROM name.

## Native settings
- Engine: mupen64plus emulator via `gym_mupen64plus`, wrapped by `MarioKartDiscreteEnv(character, course='LuigiRaceway')` (the upstream 12-action discrete controller for Luigi Raceway).
- Observation: live emulator screen pixels (the adapter exposes an RGB PNG and clips the frame to the top 240 rows; native default observation is [640, 480, 3]).
- Actions: native discrete 12 controller states (NO_OP, STRAIGHT, BRAKE, BACK_UP, SOFT_LEFT, LEFT, HARD_LEFT, EXTREME_LEFT, SOFT_RIGHT, RIGHT, HARD_RIGHT, EXTREME_RIGHT), mapping to joystick X/Y and the A/B buttons.
- Step: one `env.step()` = one emulator frame; the exam table's game-time limits 120 / 300 / 180 s are frozen as native frame budgets at 60 fps (7200 / 18000 / 10800 frames; FPS must be measured on the real emulator).
- Mode: the native `MarioKartEnv._navigate_menu()` always starts a Time Trial; the instance freezes `race_mode = time_trial`.
- Lap signal: the native `_get_lap()` HUD pixel colour check; race end: the native `_evaluate_end_state()`.
- Budget: native frame budgets 7200 / 18000 / 10800; one episode per instance, reset budget 0.
- Scoring: `completion_score` 100/0; the native reward is recorded, not used as score.
- Network: agent allowlist (model API and package registries only).

## Tasks
| Task | Family | Env id | Native budget |
|---|---|---|---|
| `mk64-luigi-lap1-i01-standard` | `luigi-lap1` | `MK64-Luigi-Lap1` | 7200 frames |
| `mk64-luigi-3laps-i02-standard` | `luigi-3laps` | `MK64-Luigi-3Laps` | 18000 frames |
| `mk64-luigi-target-i03-standard` | `luigi-target` | `MK64-Luigi-Target` | 10800 frames |

## Interface audit / calibration TODO
- `initial_state_sha256` is a calibration placeholder and the simulator fails closed on the fingerprint pin until recalibrated against a real emulator and ROM.
- The Mario Kart 64 ROM is not redistributed. The sim image needs a working `mupen64plus` + X display (`xvfb`) and the user's own ROM at `/srv/gym-mupen64plus/ROMs/marioKart.n64` (or the configured `ROM_NAME`); without it the emulator fails at init (environment fault).
- The Dockerfile's apt packages were checked on Debian bookworm (`xvfb`, `mupen64plus-ui-console`, `mupen64plus-audio-all`, `mupen64plus-input-all`, `mupen64plus-rsp-all`, `mupen64plus-video-all`, `libmupen64plus2` are available) and the Python requirements install on Python 3.12 (gym==0.25.2 + numpy/Pillow/PyYAML/mss/termcolor/opencv-python-headless); the full image build and emulator start were not run (no game ROM is shipped with the repository).
- The upstream gym-mupen64plus code targets gym==0.7.4 (old Env `_step`/`_reset` API and MultiDiscrete bounds pairs); gym==0.21.0 does not install on Python 3.12 and gym>=0.25 rejects that MultiDiscrete constructor. A small compatibility shim (or an older Python+gym base) is needed before the native env can start; this adapter therefore fails closed on the gym API layer as well as on the calibration pin.
- Emulator FPS (60) and the target time of the target exam (placeholder 150 s) must be calibrated on the real game.
- The discrete controller only has the upstream Luigi Raceway variant; do not reuse it on other courses without checking upstream.
- `oracle = none`: no reference solution is shipped and no Harbor oracle or coding-agent trial has been run yet.

## Demo

Per-exam interface demos (committed; one per exam):

- [MK64-Luigi-Lap1](demo-luigi-lap1.md) — Complete the first lap of Luigi Raceway (Time Trial) in Mario Kart 64.
- [MK64-Luigi-3Laps](demo-luigi-3laps.md) — Finish all three laps of Luigi Raceway (Time Trial) in Mario Kart 64.
- [MK64-Luigi-Target](demo-luigi-target.md) — Finish three laps of Luigi Raceway (Time Trial) inside the frozen target time in Mario Kart 64.

Each demo shows the upstream native example for that exam, the this-repo client call sequence, the expected observation shape and the frozen instance parameters. Committed per-exam demos: real recorded runs for FootsiesGym, SAPAI Gym and YGOEnv; demo-only synthetic game-style displays for PokeRL and MK64 (their native runtime still needs the legally obtained game ROM; see the Calibration TODO).
