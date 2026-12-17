# PokeRL

Source: `https://github.com/reddheeraj/PokemonRL` at commit `7a6710d2cc1214e6cd606a9fc984ce789de32d2e` (unmodified `pokemon_env.py`; MIT).
Paper: PokeRL: Reinforcement Learning for Pokemon Red (arXiv:2604.10812).

## Native settings
- Engine: PyBoy Game Boy emulator; native environment `PokemonRedEnv` wrapped by `PokemonRedWrapper(stack_frames=4)`.
- Observation: 72x80 grayscale game screen, 4-frame stacked. The adapter exposes the latest screen channel as an RGB PNG (see the interface audit).
- Actions: native `Discrete(7)`: `noop`, `up`, `down`, `left`, `right`, `a`, `b` (Start/Select are disabled by the native environment). No custom mapping.
- Step: one `env.step()` applies the action; the environment's own frame skip applies inside a step.
- Budget: frozen native step budgets 200 / 500 / 500 (house exit / Pallet Town / rival battle), from the exam table.
- Seeds: the native environment does not accept a seed; the frozen instance is the ROM plus its save state. One episode per instance, reset budget 0.
- Scoring: `completion_score` 100/0 against the native objective signal; the native reward is recorded, not used as score.
- Network: agent allowlist (model API and package registries only).

## Tasks
| Task | Family | Env id | Native budget |
|---|---|---|---|
| `pokerl-house-exit-i01-standard` | `house-exit` | `PokeRL-HouseExit` | 200 steps |
| `pokerl-pallet-town-i02-standard` | `pallet-town` | `PokeRL-PalletTown` | 500 steps |
| `pokerl-rival-battle-i03-standard` | `rival-battle` | `PokeRL-RivalBattle` | 500 steps |

## Interface audit / calibration TODO
- `initial_state_sha256` is a calibration placeholder and the simulator fails closed on the fingerprint pin until recalibrated against a real ROM and save state.
- Pokemon Red ROMs and save states are not redistributed. The evaluation host must provide a legally obtained ROM and the sequence save states at the per-instance `rom_path` (under `/srv/pokerl/roms/`); without them `PokemonRedEnv.reset()` fails (environment fault). The Python requirements (pyboy==2.6.1, gymnasium==1.1.1, numpy, Pillow, opencv-python-headless) and the `pokemon_env` import were verified in a local Linux Python 3.12 container; only the ROM/save state is missing, so no live demo recording exists.
- The house-exit success signal uses the native map-id change; the Pallet Town signal uses the native `in_grass` flag.
- The rival-battle success signal (`battle_seen` and first party Pokemon alive after the battle) is a best-effort RAM reading; the native `_get_info()` exposes no battle-won flag and this must be calibrated on a real ROM.
- The observation channel extraction (latest stacked screen channel) must be verified on the real environment.
- `oracle = none`: no reference solution is shipped and no Harbor oracle or coding-agent trial has been run yet.

## Demo

Per-exam interface demos (committed; one per exam):

- [PokeRL-HouseExit](demo-house-exit.md) — Exit the protagonist's house from the bedroom save state in Pokemon Red (PokeRL).
- [PokeRL-PalletTown](demo-pallet-town.md) — Explore Pallet Town and reach the tall grass from the exploration save state in Pokemon Red (PokeRL).
- [PokeRL-RivalBattle](demo-rival-battle.md) — Win the first rival battle from the frozen battle save state in Pokemon Red (PokeRL).

Each demo shows the upstream native example for that exam, the this-repo client call sequence, the expected observation shape and the frozen instance parameters. Committed per-exam demos: real recorded runs for FootsiesGym, SAPAI Gym and YGOEnv; demo-only synthetic game-style displays for PokeRL and MK64 (their native runtime still needs the legally obtained game ROM; see the Calibration TODO).
