# Chess v0.2 研发验收报告

**建议保留 H、S、S2-512 三档开发候选。正式 Harbor G5/C1 维持 No-Go。** Chess 是一个 Benchmark，包含一个 Standard 初始局面及 Italian、French 两种固定开局各三档，共七项候选 Exam。Agent 写代码，通过 GameClient 控制白方。原生胜、和、负分别为 100、50、0 分，正常超时或未完赛为 0，基础设施异常单列。 [七项 Exam 与资源配置](../../game_first_exam/tasks/chess-v02/README.md) · [PR #8](https://github.com/NJUAgent/Game_exam/pull/8)

## 双模型独立留出与补测

原方案预登记 96 格，因成本控制及交付调整提前收口。原轮实际派发 43 局，其中 18 局经独立回放确认终局。最后另加三局定向补测。下表包含各档的全部已派发局数。未计分包括请求或费用上限、传输问题及其他可比终局缺失。 [逐局矩阵，含全部计划格](holdout-attempts.csv) · [图表数据](figure-data.csv)

| 模型 | 对手 | 原留出派发 | 原留出胜／和／负 | 原留出未计分 | 定向补测 |
|---|---|---:|---:|---:|---|
| DeepSeek Flash | H | 9 | 3／0／0 | 6 | London 胜，Caro-Kann TLS 中断 |
| DeepSeek Flash | S | 8 | 0／0／1 | 7 | — |
| DeepSeek Flash | S2-512 | 11 | 0／1／3 | 7 | — |
| ASX gpt-6.2-sol | H | 5 | 2／0／0 | 3 | — |
| ASX gpt-6.2-sol | S | 4 | 4／0／0 | 0 | — |
| ASX gpt-6.2-sol | S2-512 | 6 | 4／0／0 | 2 | London 黑方胜 |

| 定向补测 | 实际请求 | 合法白方决策 | 独立结果 |
|---|---:|---:|---|
| DeepSeek · H · London c5 | 20 | 11 | 100 分，73.9 秒 |
| DeepSeek · H · Caro-Kann Fantasy | 43 | 0 | TLS 中断，无可比分 |
| ASX · S2-512 · London c5 | 19 | 61 | 0 分，556.8 秒，黑方胜 |

![原留出与三局定向补测](FINAL_SPRINT_FIGURE.png)

- **H 基础可完成性。** DeepSeek 在四个新开局中的三个赢过，总计 11 次派发中 4 次满分，可比终局 4/4 满分。支持保留基础档。跨开局的稳定完成率和 75% 预设门槛仍待验证。
- **S 区分证据。** ASX 在四个新开局各赢一局。DeepSeek 八局仅一个可比终局，得 0。差异方向支持保留 S，同开局可比终局仍不足以稳定估计模型差距。
- **S2-512 挑战性。** ASX 共 4 胜 1 负、2 次技术中断。London 提供了一场可比失败，说明存在可区分结果。仍需更多配对样本判断预设的非饱和目标。技术中断无棋力分数。

## 六档校准与选型

| 档位 | 对手设计 | 判断 |
|---|---|---|
| H | 固定种子的合法着法 | 保留作 Easy |
| M | 低预算搜索 | 曾测得可完成性，档位区分证据有限 |
| S | 2,000 节点自实现搜索 | 保留作 Medium |
| S+ | 加强的自实现搜索 | 中档备选 |
| S2-512 | Stockfish 17.1，512 节点 | 保留作 Hard |
| S2-32768 | Stockfish 17.1，32,768 节点 | 额外挑战 |

固定白方参考控制器对两个开局的六档共 12 格均完成独立回放并获胜。该控制器可使用引擎，衡量任务存在可达解。历史真实模型含不同请求预算和提示版本，按试次单列。 [冻结预算校准](calibration-attempts.csv) · [较早历史校准](earlier-attempts.csv) · [固定控制器结果](controller-calibration.json) · [代表棋谱与回放证据](examples/)

跨游戏对比有三个可沿用的做法。Halite 固定有限轮数并记录复盘。Tank Maze Duel 将地图与 CPU 档位交叉，报告逐局以及可比分别。OpenSpiel 固定对手并在对战协议中保持相同编码预算，保留动作轨迹和回放。Chess 采用固定开局跨档配对、统一 600 秒和 128 次白方决策，以及可复算的原生输赢。 [Halite](https://github.com/NJUAgent/Game_exam/pull/79) · [Tank Maze Duel](https://github.com/NJUAgent/Game_exam/pull/68) · [OpenSpiel](https://github.com/NJUAgent/Game_exam/pull/26)

## 复现与给维护者的问题

在 Linux 工程环境执行以下零付费检查。已安装 Harbor 0.23.0 时，`--list` 只发现任务。公开任务与代表棋谱均使用开发开局，原留出矩阵用 A–D 表示局面，完整位置、原始会话和参考控制器留在审计归档。

```sh
python scripts/prepare_games.py --suite chess-v02 --validate-only
python ci_checks/check-games.py
harbor run --game-suite chess-v02 --standard --list
python game_first_exam/tests/test_game_harbor.py
python docs/chess-v02/verify_replays.py
```

[视频 Demo](chess-v02-demo.mp4) 包含 Standard 初始局面和六个开发候选的离线参考棋谱回放。真实模型验证与演示棋谱的来源不同。历史真实评测采用严格 600 秒、128 次白方决策和最多 80 次 Responses。候选 Harbor 集成用可信 monitor 截止时间限制服务端接受新动作。维护者需核对时间原点、正在执行的动作及 Provider 请求的取消语义。仍需确认正式资源等价、Provider 准入、公共 Codex 工具 Profile、Stockfish Agent 隔离与源码许可分发，并决定三档候选的正式纳入方式。

**Computer Use 标注。** 清晰棋盘与离散动作适合未来视觉及 GUI 控制。可复用原生局面、对手、评分和独立回放。当前实现为 GameClient Coding Agent，Computer Use 未接入、未测试，两种模式分别评估。
