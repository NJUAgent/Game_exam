# FootsiesGym

Source: `https://github.com/como-research/FootsiesGym` at commit `f0c36a81686b409a427e05ced0098ed5c65b78ad` (`footsies-gym==1.2.0`, GPL-3.0).
Paper: FootsiesGym: A Fighting Game Benchmark for Two-Player Zero-Sum Imperfect-Information Games (arXiv:2607.06514).

## Native settings
- Engine: `footsiesgym.make(backend='c', device='cpu', headless=True, ...)` (the C/CUDA port of HiFight's Footsies, bit-identical to the Unity game; the C library compiles on first use).
- Observation: the adapter exposes the agent's structured state features as JSON (the 83-feature native observation, split into named fields: own and opponent position/velocity/health/action state), plus `legal_actions`.
- Actions: the native discrete 6-action space (`none`, `back`, `forward`, `attack`, `back_attack`, `forward_attack`; `use_special_charge_action=False`).
- Opponent: a frozen rule policy on seat p2 (`attack` / `counter` / `competitive`) implemented inside the adapter.
- Budget: native `max_t = 3600` steps (the exam table's 3600-step limit), `frame_skip=4`, `action_delay=8`.
- Win signal: the native round rewards (the adapter compares the total duel reward of both seats at the native ending).
- Scoring: `completion_score` 100/0.
- Network: agent allowlist (model API and package registries only).

## Tasks
| Task | Family | Env id | Native budget |
|---|---|---|---|
| `footsies-basic-fight-i01-standard` | `basic-fight` | `Footsies-BasicFight` | 3600 steps |
| `footsies-counter-attack-i02-standard` | `counter-attack` | `Footsies-CounterAttack` | 3600 steps |
| `footsies-competitive-fight-i03-standard` | `competitive-fight` | `Footsies-CompetitiveFight` | 3600 steps |

## Interface audit / calibration TODO
- `initial_state_sha256` is a calibration placeholder and the simulator fails closed on the fingerprint pin until recalibrated against a real footsies-gym run.
- The adapter's rule opponents are frozen placeholders; the exam table's "learned policy" opponent for the competitive exam must be replaced by a pinned trained policy (with weights) before official use.
- The native observation feature slicing and the reward/winner comparison must be verified against a real footsies-gym build (the C backend compiles on first use and needs a C compiler, so the sim Dockerfile installs `build-essential`).
- `oracle = none`: no reference solution is shipped and no Harbor oracle or coding-agent trial has been run yet.
