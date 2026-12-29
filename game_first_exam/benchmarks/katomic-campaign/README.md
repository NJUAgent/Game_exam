# KAtomic Campaign

`--game-suite katomic`（3.1.0）把 KDE KAtomic 默认关卡集的 **83 关放进同一局，限时 60 分钟**。每次试验只有一个 Harbor coding agent、一个工作区和一个模拟器。Agent 可以随时观察、写程序、运行搜索、修改程序和换关。排名看一小时内解出的不同关卡数。

## 运行与排名

在仓库根目录执行。下例使用仓库的 DeepSeek 配置，需要预先配置对应模型凭据。每个参赛模型使用独立的 job 名。

```sh
harbor run --game-suite katomic --standard --list
harbor run --game-suite katomic --standard -c configs/harbor/codex-deepseek.json \
  --plugin game_harbor:GameRecords \
  --jobs-dir ../Game_exam-local/jobs --job-name katomic-entry-deepseek

python game_first_exam/benchmarks/katomic-campaign/leaderboard.py ../Game_exam-local/jobs/katomic-entry-*
```

榜单接受一个或多个 Harbor job 目录，每个有效 **trial** 单独占一行。默认输出 Markdown；加 `--json` 可查看逐关首通时间、原生滑移数和名次。只读原始记录，通过 Harbor 锁核对保留的运行副本，用题面交付记录的 `exam_digest` 核对源任务，另核对实例、预算、隔离网桥和独立 verifier 结果。保留 job 与 `jobs/prepared/` 中对应的运行副本。缺失证据、不兼容配置和基础设施故障不入榜。

1. 首通关数降序，同一关只记一次。`campaign_score = round(100 × 首通关数 / 83, 6)`，`return` 为首通关数，`success` 仅表示 83 关全部完成。
2. 同关数时，达到该关数的用时越短越好。由 Harbor `agent_execution.started_at` 至模拟器接收最后一条首通命令计时，包含首次请求之前的编程时间。零通关没有首通时间。榜单截止于 3600 秒或 agent 提前结束，以较早者为准，收尾阶段的迟到通关不入榜。
3. 再比较同一截止时间前接受的命令总数，越少越好。包括导航、重开和没有移动棋子的滑移命令。三项相同并列。

客户端的 `time_left_s` 已取模拟器剩余时间与会话监控截止时间的较小值，不需再次扣除请求前耗时。无额外步数上限，不能重置整局。

## 选关与原生规则

从第 1 关开始。`from katomic_client import GameClient` 提供标准的 `observe()`、`step()` 和下列便捷方法。详见[任务说明](../../tasks/katomic-campaign/katomic-campaign-i01-standard/instruction.md)。

| 方法 | 行为 |
|---|---|
| `levels()`、`progress()` | 查看每关状态、当前关、首通顺序、总命令数和服务剩余时间；不消耗命令 |
| `select_level(n)` | 任选 1–83 关；未完成的棋盘和步数可续玩，已通关可重玩 |
| `skip()` | 进入编号靠后的下一未通关关卡，从 83 循环至 1 |
| `restart()` | 只清空当前棋盘的进度，首通记录和全局计数保留 |

原生过关时自动切换到下一未通关关卡。以返回的 `last_solved` 确认刚刚解出的关卡，按 `level` 和 `board` 继续行动。终局 `metrics.levels` 保留每关首次获胜或未解时的最后棋盘。单关组装分（位置 40、邻接 40、过关 20）只供分析。

## 来源和验证

基于 [KDE KAtomic 22.12.3](https://invent.kde.org/games/katomic/-/tree/1975ee4b967b16b5565198d39b36003fa22cc5a7)。`katomic-campaign-files` 提供跨关管理、客户端、配置和计分。`LevelSet` 加载 `default_levels.dat`，首次进入每关时核对冻结的棋盘与目标摘要。滑移和过关仍由 `PlayField` 判定。跨关保存原子位置和步数、自动选关、首通计时和榜单属于评测层。Agent 只见符号观测，网络仅放行模型 API。观战和回放使用 800×600 原生画面，通关命令保留胜利棋盘并标注进度。

用 `configs/harbor/oracle.json` 或 `configs/harbor/nop.json` 替换上面的 agent 配置即可跑对照。部分参考程序两次通过第 1 关、一次通过第 36 关，预期累计 2 关、2.409639 分；空操作为 0 分。[原生测试](../../tests/test_katomic_campaign.py)逐关核对全部开局，并覆盖续玩、重开、去重、超时结算与伪造分数拒绝。

## Harbor 0.31.0

`coding`：跨关搜索、导航及棋盘滑移命令。使用标准客户端和会话截止时间；默认按运行配置装配受限网络，独立离线验分。不同观测条件分别报告。历史校准数据不作为新版本成绩。

可选 `--plugin katomic_campaign_spectator:GameSpectator` 使用公共 PNG 观战插件，将可信模拟器的末帧写到作业目录 `live/<trial>.png`。
