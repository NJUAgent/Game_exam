# Lix

[Lix 0.10.36](https://github.com/SimonN/LixD/tree/v0.10.36) is a Lemmings-style single-player puzzle game. A Harbor coding agent uses the standard Python client to advance the native simulation or assign a skill to a lix. The agent sees the current map drawn with Lix’s terrain, gadgets and sprites, alongside lix positions, activities and the skill inventory.

| Family | Level | Native rescue requirement | Focus |
|---|---|---:|---|
| `gap-crossing` | Gap Crossing | 7 of 8 | Build terrain across lethal gaps while the group follows |
| `switchback` | Switchback | 10 of 10 | Open a route through obstacles and manage the crowd around the turn |
| `split-rescue` | Split Rescue | 12 of 12 | Coordinate separate groups with a shared stock of skills |

The three custom Game Exam levels are frozen native text assets. The engine starts at its native single-player tick 45. Reading observations pauses the simulation. A wait advances 1–15 updates. An accepted assignment advances one update. A refused assignment spends one client action without advancing native time. The episode ends when native verification would stop for a solved puzzle or no lix remaining. Game Exam also applies 1,200 client actions and 1,200 seconds of wall time per task, with a single life cycle and no reset. The primary metric `rescue_score` is `100 × min(saved, required) / required`. Saving 6 of 10 earns 60 points, and saving 10 earns 100. The protocol reward increments with newly saved lix. The verifier also reports native completion as `success`.

The bridge adds a headless command entry point to the pinned engine. The server records the native replay text with its embedded level, as well as map frames. The offline verifier checks the isolated simulator’s final metrics. Native adapter tests compare full reference episodes against Lix’s independent `--verify` command. The live adapter uses the common action budget in place of the batch verifier’s five-minute idle cutoff.

```bash
harbor run --game-suite lix --standard --list
harbor run --game-suite lix --standard -c configs/harbor/oracle.json \
  --plugin game_harbor:GameRecords \
  --job-name lix-oracle -y
harbor run --game-suite lix --standard \
  -c configs/harbor/codex-deepseek.json -k 4 \
  --job-name lix-calibration -y
```

Suite 2.0.0 uses a 100-point rescue score and allows one loss in Gap Crossing by lowering its native target from 8 to 7. On December 13, 2026, fresh Harbor trials with Codex 0.167.1 and `deepseek-flash` high averaged 35.71 for Gap Crossing, 18.75 for Switchback, and 18.75 for Split Rescue, with four valid trials per level and no native completions. These score means meet the intake targets: above 30 and below 60 for Gap Crossing, and below 30 for the other levels. The two harder levels differ in mechanics, but this sample does not separate them by mean score.

`GameSpectator` exports the latest map frame during play. Harbor collects `replay.mp4`, `replay.last.png` and `lix-replay.txt`. Open the last file in the pinned Lix GUI with `lix /path/to/lix-replay.txt`. Lix can continue past the last assignment of an unfinished episode. `final.json` records the state at the live cutoff. The MP4 samples one native map frame per client action, so playback speed depends on the wait lengths.

The upstream source archive and D bindings are checksum-pinned. The simulator builds with Debian Trixie's LDC because Lix uses language traits unavailable in Bookworm's compiler. The engine and artwork used from upstream are covered by CC0, with separate terms for the bundled font. The native image retains the upstream copying notice. [Upstream copying notice](https://github.com/SimonN/LixD/blob/v0.10.36/doc/copying.txt)

## Harbor 0.31.0

`coding`：像素地图与技能、坐标混合命令。使用标准客户端和会话截止时间；默认按运行配置装配受限网络，独立离线验分。不同观测条件分别报告。历史校准数据不作为新版本成绩。

可选 `--plugin lix_spectator:GameSpectator` 使用公共 PNG 观战插件，将可信模拟器的末帧写到作业目录 `live/<trial>.png`。
