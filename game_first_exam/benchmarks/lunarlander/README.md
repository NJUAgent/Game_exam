# LunarLander

Fly a discrete Gymnasium LunarLander-v3 with a Python program using GameClient. The simulator advances one native Box2D step per accepted command. It supplies the eight state components and flight counters. Video stays on the spectator side.

## Flight profiles and scoring

The [20 tasks](../../tasks/lunarlander/README.md) fix the seed, wind, turbulence, gravity and decision budget. Some tasks begin mid-flight after fixed coast or side-thruster inputs. The opening is part of initialization. Native physics and the internal clock progress during that prefix. The measured return, fuel and public decision count start at handoff. The frozen opening actions and limits are defined in `instance_schema.py`.

The primary metric is `landing_score` in [0, 1]. An incomplete run or crash earns 0. A native safe landing earns one point plus one for each passed check, divided by the number available including landing. The suite averages the 20 scores. The success flag and `win` require all checks. This single-flight grade is separate from Gymnasium's multi-episode leaderboard.

Each flight targets a minimum native cumulative reward. Optional checks constrain final horizontal offset, speed and absolute tilt before first leg contact, and fuel. Speed uses the norm of the two scaled observation velocities. Fuel units follow the native penalty ratio, 10 per main burn and 1 per side burn. A missed budget only affects that test. The pilot can still recover. Native termination and reward are unchanged.

Calm retains the Gymnasium feedback heuristic. Other reference flights replay verified inputs for each fixed opening. The negative control coasts until failure. Version 4 tightens selected flight objectives, without changing the grade formula, physics or agent time limit. Compare versions using the same task set and objectives.

## Verification

Run `harbor run --game-suite lunarlander --standard --list` for discovery. Run `bash game_first_exam/tests/benchmarks/lunarlander/verify_harbor.command` for all oracles and a losing control. The simulator image pins Gymnasium and Box2D. Its dependency installer uses a Tsinghua mirror and the native test image allows PIP_INDEX_URL overrides.
