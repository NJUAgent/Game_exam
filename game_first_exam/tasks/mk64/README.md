# Mario Kart 64 Gym

Source: `https://github.com/bzier/gym-mupen64plus` at commit `61228ff1d028f0eaf7215bd4446aee6ff7883951` (MarioKart64 environment over mupen64plus; unmodified).

## Exam table (MiniHack format; one trial per instance)

| Exam | Task | Input / output | Scoring | Limit | Retry | Notes | Reviewer |
|---|---|---|---|---|---|---|---|
| Easy | Complete the first lap of Luigi Raceway | RGB image / controller actions | complete 100; fail 0 | 7200 control steps (120 s at assumed 60 Hz), 600 s | once | fixed character/course, menu-navigated start | [] |
| Medium | Complete all three laps of Luigi Raceway | same | complete 100; fail 0 | 18000 control steps (300 s at assumed 60 Hz), 600 s | once | Time Trial | [] |
| Hard | Complete three laps of Luigi Raceway within 1.25x the expert reference time | same | complete 100; fail 0 | 10800 control steps (180 s at assumed 60 Hz), 600 s | once | needs a recorded valid expert trajectory | [] |
| Expert | Complete three laps on each of three hidden courses, each inside its own time limit, with one program | same | all three courses 100; else 0 | 18000 control steps (300 s at assumed 60 Hz) and 600 s per course (3 courses, 1800 s total) | once per course | hidden courses/time limits; frozen program; generalization | [] |

## Native settings
- Engine: `MarioKartDiscreteEnv(character='mario', course=...)` (gym-mupen64plus, mupen64plus + Xvfb), 12 discrete controller actions; one action = one native controller-server step returning the next emulator screen (upstream frame skip / 60 Hz cadence uncalibrated, see Calibration TODO).
- Observation: the full native 640x480 RGB emulator frame as PNG (`image_height` 480, `image_width` 640); the HUD shows the lap counter and race timer; no state numbers are supplied beyond the frame.
- Native environment complexity: the real environment runs Mario Kart 64 on the mupen64plus emulator (Xvfb + OpenGL plugin) with a legally obtained ROM: 3D track/physics rendering, 3-lap Time Trial, 12 discrete controller actions (joystick X/Y plus A/B button combinations mapped from the upstream `MarioKartDiscreteEnv`), HUD-pixel checkpoint/lap progress rewards and end-race pixel detection, 8 characters and 16 courses selected through native menu navigation, and restart requires menu navigation. The repo demo images are authored pseudo-3D illustrations (watermarked SYNTHETIC DEMO), not emulator captures, because the ROM is not redistributed; they document the interface, controls and objective limits only, not native visual fidelity.
- Courses: the upstream `MarioKartEnv` course map has 16 native courses (`_set_course` + menu navigation); the Easy/Medium/Hard exams use LuigiRaceway, the Expert exam freezes three hidden courses in the instance and runs them consecutively in one episode (fresh native env per course).
- Hard target: `target_time_s = 1.25 * expert_reference_time_s`; the current 120 s / 150 s values are calibration placeholders until a valid expert trajectory is recorded.
- Expert hidden test data: course list and per-course targets are stored in the frozen instance and not disclosed in the instruction or observation; one frozen program must handle the reset/menu transition between courses.
- Extra verifier: `metric_rules.validate_metrics` checks the lap/finish/time conditions, the per-course counters (`courses_played == courses_total`, `courses_won`) and the Expert all-courses requirement; success is computed from these validators, not from the native terminated flag alone.
- Network: agent allowlist (model API and package registries only).

## Tasks
| Task | Family | Env id | Total native budget |
|---|---|---|---|
| `mk64-luigi-lap1-i01-standard` | `luigi-lap1` | `MK64-Luigi-Lap1` | 7200 control steps |
| `mk64-luigi-3laps-i02-standard` | `luigi-3laps` | `MK64-Luigi-3Laps` | 18000 control steps |
| `mk64-luigi-target-i03-standard` | `luigi-target` | `MK64-Luigi-Target` | 10800 control steps |
| `mk64-three-courses-i04-standard` | `three-courses` | `MK64-ThreeCourses` | 54000 control steps |

## Interface audit / calibration TODO
- `initial_state_sha256` is a calibration placeholder and the simulator fails closed on the fingerprint pin until recalibrated against a real emulator and ROM.
- The Mario Kart 64 ROM is not redistributed. The sim image needs a working `mupen64plus` + X display (`xvfb`) and the user's own ROM at `/srv/gym-mupen64plus/ROMs/marioKart.n64` (or the configured `ROM_NAME`); without it the emulator fails at init (environment fault).
- The Hard exam requires a recorded valid expert trajectory to calibrate the expert reference time; the Expert exam requires recorded expert trajectories (or verified time limits) for its three hidden courses. The current targets/course list are placeholders.
- The Expert multi-course path uses the upstream course map/menu navigation; it has not been validated against a real ROM. The upstream gym-mupen64plus code also targets gym==0.7.4; the adapter fails closed on the gym API layer as well as on the calibration pin.
- The adapter now exposes the full 640x480 emulator frame (an earlier crop kept only the top 240 rows; fixed) and the full observation shape is documented in the demo docs; this must still be validated against a real ROM.
- The Dockerfile's apt packages were checked on Debian bookworm and the Python requirements install on Python 3.12; the full image build and emulator start were not run here (no game ROM is shipped with the repository).
- Emulator FPS (60) must be calibrated on the real game.
- `oracle = none`: no reference solution is shipped and no Harbor oracle or coding-agent trial has been run yet.

## Demo

Per-exam interface demos (committed; one per exam):

- [MK64-Luigi-Lap1](demo-luigi-lap1.md) — Complete the first lap of Luigi Raceway (Time Trial) in Mario Kart 64.
- [MK64-Luigi-3Laps](demo-luigi-3laps.md) — Finish all three laps of Luigi Raceway (Time Trial) in Mario Kart 64.
- [MK64-Luigi-Target](demo-luigi-target.md) — Finish three laps of Luigi Raceway (Time Trial) within 1.25x the frozen expert reference time in Mario Kart 64.
- [MK64-ThreeCourses](demo-three-courses.md) — Complete three hidden three-lap Time Trial courses, each inside its own frozen time limit, using one program (Mario Kart 64).

Each demo shows the upstream native example for that exam, the this-repo client call sequence, the expected observation shape and the frozen instance parameters. Committed per-exam demos: real recorded runs for FootsiesGym, SAPAI Gym and YGOEnv; demo-only synthetic game-style displays for PokeRL and MK64 (their native runtime still needs the legally obtained game ROM; see the Calibration TODO).
