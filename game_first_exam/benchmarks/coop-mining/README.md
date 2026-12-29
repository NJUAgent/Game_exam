# Melting Pot 2.0 · Coop Mining

Game Exam freezes four single-focal scenarios with five native background
miners. The model controls the evaluated miner through the
standard Python game client. All six players advance on each submitted action.
The public view contains the native 88×88 egocentric RGB image, beam readiness,
and score feedback. The recorder uses the native 216×216 spectator view.

| Task family | Native scenario | Seed | Background behavior | Reference target |
| --- | --- | ---: | --- | ---: |
| `cooperators` | `coop_mining_0` | 7 | Five gold-seeking partners | 348 |
| `mixed-residents` | `coop_mining_1` | 3 | Five miners alternate between iron and gold | 232 |
| `partner-choice` | `coop_mining_5` | 3 | Four iron-seekers and a sampled partner that mines gold | 433 |
| `iron-competition` | `coop_mining_2` | 3 | Five iron-seekers competing for the same deposits | 35 |

The simulator pins upstream commit `700f646626c46b34292ae72b7007305afc85e8c0`, its
Lab2D wheel and the v2.0.0 `coop_mining/puppet_0` asset. The upstream source is
licensed under Apache 2.0. Its reward gives one point for iron and eight points
to each of the two miners who extract a gold deposit together. Native endings
are preserved. Game Exam applies a common 1,000-action cap and a 3,600-second
wall-clock backstop. Reading observations and planning leave native time paused.

Suite 2.0.0 uses `normalized_score = 100 * target_fraction` as its primary
metric. `target_fraction = min(1, native_return / target)`. Each target is an
attained total from an independently generated frozen reference action trace.
The first three references use upstream mining policies. The iron-competition
reference uses a local planner with the full board and positions for verification.
Reaching the target is a success flag, not a native termination. The verifier
checks the sealed focal return against `iron + 8 * gold`, the beam cooldown,
the two score fields and the bound instance. It does not replay the policy.
The `family_macro` score averages the four family means with equal weight;
a filtered run is not a full-suite score or an official Melting Pot result.

The native game has stochastic endings from 1,000 frames and an upper bound
of 5,000. The 1,000-action Game Exam cap can end a still-live game; on that
step a native ending takes precedence. Harbor counts startup and planning
against the session. The service clock starts with the first observation or
accepted action; the client caps remaining seconds using the session monitor.
Only coding agents have a task instruction. Image-only delivery would omit
beam readiness and reward feedback.

```bash
harbor run --game-suite coop-mining --standard --list
harbor run --game-suite coop-mining --standard -c configs/harbor/oracle.json \
  --plugin game_harbor:GameRecords --plugin mining_spectator:GameSpectator
harbor run --game-suite coop-mining --standard -c configs/harbor/codex-deepseek-high.json \
  --plugin game_harbor:GameRecords --plugin mining_spectator:GameSpectator
```

Use Harbor 0.31.0 and Linux amd64 (the pinned Lab2D wheel uses CPython 3.9).
The source tasks declare `public` for assembly. The default restricted run
allows only the simulator and, for a model agent, its configured API host;
setup and verification are offline. The optional read-only spectator writes
`live/<trial>.png` outside the agent. Harbor collects the MP4 and final frame.
For a one-episode Oracle check add `--family cooperators` to the Oracle command.
Expect 1,000 actions, 348 points, a primary score of 100 and a complete
`game-report/summary.json`. Keep the prepared tasks and native records.

Historical results **before suite 2.0.0** (different instructions and runtime):
Codex 0.167.1 with `deepseek-flash` at high reasoning effort scored
32.04% on cooperators (2 trials), 29.79% on partner choice (4), 16.59% on
mixed residents (2) and 12.86% on iron competition (4). These are mean
target fractions across equivalent frozen instances, including earlier
suite versions where the task configuration and reference replay are
identical. Eleven trials reached 1,000 actions and one stopped at 998.
