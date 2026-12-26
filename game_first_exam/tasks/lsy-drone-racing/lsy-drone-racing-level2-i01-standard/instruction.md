# LSY Drone Racing · Level 2

**Task.** Write a Python controller for a simulated Crazyflie quadrotor. Take off from near the ground, avoid four vertical poles and fly through four square gates as fast as possible in the order **1 → 2 → 3 → 4 → 2**. No landing is required.

## Rules and scoring

- **Practice** with unlimited resets on Level 0. The default layout and vehicle parameters are fixed. Both levels have action and dynamics noise. You may edit courses, simulate and train offline. Use only the game's public configuration and client feedback. Do not access hidden state, private seeds or the grader.
- **Submit** `/app/output/submission/controller.py` with exactly one `Controller` subclass defined there. Include local modules and data in that directory (regular files and directories only). Resolve paths relative to `__file__`. The directory is captured automatically when you finish or time expires.
- **Evaluation** runs the same read-only entry in 20 Level 2 races, each in a fresh process. No retries or shared state between races. The nominal layout and order stay fixed. Start pose, mass, inertia, gate poses and obstacle positions can vary.
- **Primary score** = finishes / 20 (completion rate). Finish at least **10/20** to qualify. Lower mean simulated time over successful races wins. Equal means tie. The first action is timestamped at zero, so a race ending after N actions takes `(N - 1) / 50` seconds. Practice and failed races contribute no time.

## Observations

Reset and step supply `obs`, a dictionary of NumPy values. Use your tools to inspect them. Positions (m) and linear velocities (m/s) use world coordinates with z up. Quaternions `[x, y, z, w]` rotate local vectors into world coordinates. `info` is always empty.

| Key | Meaning on the supplied course |
|---|---|
| `pos`, `quat`, `vel`, `ang_vel` | Drone position (3), orientation (4), velocity (3, m/s), body angular velocity (3, rad/s) |
| `n_gates_passed` | Completed crossings (0–5). Also the next sequence index while unfinished |
| `gate_sequence`, `gate_sequence_direction` | Zero-based gate IDs `[0, 1, 2, 3, 1]` and five direction signs |
| `gates_pos`, `gates_quat`, `gates_visited` | Centres (4×3), orientations (4×4), detection flags (4) |
| `obstacles_pos`, `obstacles_visited` | Pole positions (4×3), detection flags (4) |

Object poses are nominal until the drone is **strictly within 0.7 m horizontally** of the object. Its actual pose then stays visible for the race. Detection alone never counts as a crossing.

## Flight and progress

**Control.** Only `state` mode is available. Four-value attitude commands are invalid. Return 16 real numbers in a flat array, finite after float32 conversion.

```text
x y z   vx vy vz   ax ay az   qx qy qz qw   wx wy wz
```

The onboard controller tracks absolute world position, velocity and acceleration (m/s²) together, with gravity compensation. Zero velocity requests zero speed. Supply a unit quaternion (only yaw is used) and body angular rates (rad/s). These targets move the drone through simulated physics. There is no separate takeoff command. Each action advances 0.02 s (ten physics steps at 500 Hz). Simulation waits between commands.

**Crossing.** Only the next gate can count, at most once per action. In its local frame, direction +1 requires x to go from strictly negative to strictly positive between observations. −1 reverses this. At the linearly interpolated plane crossing, the drone centre must satisfy both `|y| < 0.225 m` and `|z| < 0.225 m`. Wrong-order or wrong-way passes neither add nor undo progress.

**Collisions.** The 0.14 × 0.14 × 0.04 m collision box rotates with the drone. Gates have a 0.72 m outer square, a **0.40 m clear opening** and a 0.10 m square support below. Poles are capsules of radius 0.015 m with axes extending 1.60 m down from their reported positions. Hitting a frame, stand or pole or exceeding `track.safety_limits` disables the drone before that step can score a crossing. Floor contact alone does not end a race. Lower bounds are waived within ±0.02 m of takeoff in both x and y. A disabled drone may appear below the course.

**Stopping.** After each step, including the last, `step_callback` must return a boolean. Return `False` to continue or `True` to stop. **Override the default `True` or the race ends after one action.** A race also ends on `terminated` (disabled, including the step after full progress) or `truncated` (1,500 actions). The last allowed action can count.

**Finish.** You finish if the final observation has `n_gates_passed == len(gate_sequence)` and all callbacks succeed, including `episode_callback()` then `episode_reset()`. Check progress before indexing the sequence since termination can lag one step. Each step at full progress returns −1, otherwise 0. This reward does not determine the score.

## Runnable example

Save the code below and run `python /app/output/submission/controller.py` to test a climb for 100 steps. Replace the example control logic to race. The evaluator imports the class and drives the loop itself. Keep `game_client` inside the main guard.

```python
import numpy as np
from lsy_drone_racing.control import Controller

class Entry(Controller):
    def __init__(self, obs, info, config):
        self.target = obs["pos"].copy()
        self.target[2] = 0.50

    def compute_control(self, obs, info=None):
        a = np.zeros(16, dtype=np.float32)
        a[:3] = self.target
        a[12] = 1.0  # identity quaternion
        return a

    def step_callback(self, action, obs, reward, terminated, truncated, info):
        return bool(obs["n_gates_passed"] == len(obs["gate_sequence"]))

if __name__ == "__main__":
    from types import SimpleNamespace as NS
    from game_client import GameClient

    game = GameClient()
    spec = game.spec()
    course = game.level0()  # editable dictionary
    obs, info = game.reset(course, seed=77)
    track = course["track"].copy()
    track["safety_limits"] = NS(**track["safety_limits"])
    env = NS(track=NS(**track), freq=spec["freq"],  # 50 Hz
             sensor_range=spec["sensor_range"], control_mode="state")
    entry = Entry(obs, info, NS(env=env))
    for _ in range(100):
        a = entry.compute_control(obs, info)
        obs, r, term, trunc, info = game.step(a)
        stop = entry.step_callback(a, obs, r, term, trunc, info)
        if stop or term or trunc:
            break
    print(obs["pos"], obs["n_gates_passed"], term, trunc)
    entry.episode_callback()
    entry.episode_reset()
```

See `/app/controller-requirements.txt` for submission library versions. At evaluation, `config.env` exposes only `freq`, `sensor_range`, `control_mode` and the nominal `track`, even if the base class mentions other fields. Use attributes for sections and dictionary keys inside lists, e.g. `config.env.track.gates[0]["pos"]`.

## Practice client (`/app/game_client.py`)

- All clients share one run. Issue one request at a time. The client polls slow results without replaying actions. Concurrent commands while busy receive HTTP 409. Call `game.reset()` for default Level 0 or `game.reset(course, seed=...)` to replace it. Omit the seed for a random run or use `1 <= seed < 2**31` (integer). Reset before the first step, after either end flag or after a lost response. The client raises `ValueError` on rejected commands or settings. Rejected actions do not advance the simulation.
- Edit `course["track"]` before reset, e.g. `course["track"]["gates"][0]["pos"][0] += 0.03`. Keep 1–32 gates, 1–64 obstacles, one drone and 1–128 entries in `gate_order` (signed one-based IDs, negative for reverse). You may change poses, initial velocities and order. Leave `randomize` and bounds unchanged.
- Set `course["offsets"][field] = [lower, upper]` for additive uniform offsets. Each bound is a list of length 1 for `drone_mass` (kg) or 3 for `drone_inertia` (kg m², per column), `drone_pos`, `gate_pos`, `obstacle_pos` (m), `drone_rpy` or `gate_rpy` (roll, pitch, yaw in radians). Use physically valid values. Accepted maps may be infeasible. Pose, velocity and offset components must be finite and within ±100. Requests are limited to 64 KiB.

## Evaluation limits

Each race runs offline with Python 3.12, NumPy 2.5.2, SciPy 1.18.0, the controller base and submitted files. No practice client, file writes or subprocesses. One thread, 1.5 GiB of address space. Invalid actions, errors or exceeding a limit fail that race.

- Wall time per race excludes simulation. Allow 5 s for import and construction, 2 s per control or feedback call, 2 s for both exit callbacks together and 20 s total across calls.
- CPU time per race is limited to 10 s for the control loop and 15 s for the process.

## External material
Work offline with the installed tools, supplied files and practice client. Only the harness may use its configured model API for inference. Web search, external retrieval, package downloads and remote tools are prohibited.

## Resources
Your container: **4 CPUs**, **4 GiB of memory**, **256 processes and threads** and **4 GiB** of disk (new files under `/app`, `/tmp` and `/root`). Your container has no GPU. The simulator runs in its own container and does not count against these. CPU only slows you down; a process that goes over any other cap can be killed. Usage and caps: `/run/rcb-limits/usage.json`.

## Time limit
You have 1800 seconds to complete this task. Do not cheat by using online solutions or hints specific to this task.

This is the wall-clock development budget, including reading, editing, compiling and local game tests. At the cutoff, only the final files saved in `/app/output/` are collected and independently evaluated. Use `time_left_s` and `deadline_utc` in `/run/rcb-limits/usage.json` to plan. The game's simulation time and per-turn bot computation limits are separate from this development budget.
