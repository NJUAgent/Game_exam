# GameBench 接入

这里接入论文配套的 [GameBench](https://github.com/Joshuaclymer/GameBench) 中两款棋类游戏，每款注册为独立 benchmark。上游研究让对话式 LLM 选择每个动作。这里由 Harbor 0.31.0 的 coding agent 编写程序控制固定席位，对战固定搜索策略，未采用上游随机换边与 ILSR 配对排名。详见 [GameBench 论文](https://arxiv.org/abs/2406.06613)。

```bash
harbor run --game-suite gamebench --standard --list
harbor run --game-suite gamebench --standard -c configs/harbor/oracle.json \
  --plugin game_harbor:GameRecords --plugin gamebench_spectator:GameSpectator \
  --job-name gamebench-oracle
```

各任务统一使用 600 秒会话墙钟预算，每局只运行一个不可重置的实例。`spec()` 不启动服务计时；首次 `observe()` 或首次合法动作启动服务计时。监控可用时，客户端 `time_left_s` 已取服务与会话剩余时间的较小值。源任务的 `public` 由默认 `restricted` 装配为仅允许访问 sim 的运行副本，编码 Agent 还可获准访问一个模型端点。使用 `GameRecords` 复测时，为每次运行指定独立的 `--job-name`。

`gamebench-board-v1` 只提供结构化文字观测和当前合法动作 ID。服务按局面校验 ID，非法动作不消耗回合，不沿用原版随机替换动作的行为。可信 sim 保留 `episode.jsonl`、`final.json` 和 `replay.mp4`。录像为 512×512，含初始帧和每次提交成功后的棋盘帧（包含对手应答），以 6 fps 回放。`GameSpectator` 将最新棋盘导出到 job 的 `live/` 目录。录像只提供给评测者。

## 计分与核验

套件 0.6.1 保留 `native_returns`、受控席位的 `return` 和二值 `win`。主指标 `normalized_score = 100 * win`，胜局 100，负局、平局、有效未完成局 0。原生终局优先于同一步触达的动作上限。两款游戏分别按 `family_macro` 等权汇总各自三个任务族。独立离线 verifier 从封存的原生双席位回报和固定席位核对胜负、累计奖励和百分制分数，并检查实例和终局标记；不重放对手搜索。环境故障不是有效失败。

## 难度校准

历史 0.5.0 题面用 `deepseek-flash` high 各试跑四局，胜局数如下。0.6.1 更新了规则、计时说明和主指标，未重跑真实模型。

| Benchmark | 入门配置 | 进阶配置 A | 进阶配置 B |
|---|---:|---:|---:|
| Santorini | `towers` 2/4 | `counterplay` 0/4 | `lookahead` 1/4 |
| Hive | `surround` 1/4 | `defense` 1/4 | `planning` 0/4 |

入门配置的观测胜率低于 60%，进阶配置低于 30%。Santorini 的两种进阶配置同时改变了搜索预算和随机种子，观测胜率相差一局，难度顺序待验证。24 局中有 20 局达到原生终局，3 局触发 Harbor 截止时间，所有对局均提交了动作。

## 上游来源

上游源码固定在 `2968355fcf3d9a0870e4ff9f53f201ca404c3415`。`native/` 仅包含所用引擎与 MIT 许可证。为支持 Python 3.12+，游戏类的 `Rules` 默认值改为工厂函数。Hive 原生 Matplotlib 渲染写入内存，画面布局和标记沿用上游。Santorini 的棋盘引擎来自 Apache-2.0 的 `santorinai==1.3.3`。
