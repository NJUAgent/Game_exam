# Elevator Saga

Elevator Saga 是单人编程调度游戏。原版玩家编写 JavaScript，通过空闲、呼梯等事件安排轿厢停靠，按关卡的原生条件判胜。这里使用 Harbor coding agent，程序从 `GameClient` 读取 JSON 调度面板，并提交每台电梯的停靠队列和方向灯命令。

| `--family` | 原生关卡 | 楼层 / 电梯 | 原生胜利条件 | Seed | Oracle 结果 |
|---|---:|---:|---|---:|---|
| `throughput` | 5 | 6 / 4 | 68 秒内运送 100 人 | 42 | 264 步，100 人 / 65.92 秒 |
| `high-rise` | 17 | 21 / 5 | 80 秒内运送 110 人 | 42 | 302 步，110 人 / 75.27 秒 |
| `wait-budget` | 15 | 8 / 6 | 运送 120 人，最长等待不超过 14 秒 | 7 | 543 步，120 人 / 最长等待 11.27 秒 |
| `dense-traffic` | 13 | 9 / 5 | 运送 100 人，最长等待不超过 15 秒 | 7 | 397 步，100 人 / 最长等待 14.98 秒 |

第 13 关的原生乘客产生率为每模拟秒 1.1 人，第 15 关为 0.9 人。第 13 关楼层更多、轿厢更少。各任务统一使用 600 秒 agent 墙钟时间、600 条有效命令和一次评测试次，重置预算为零。

v3.0.0 主分 `dispatch_score`：运送比例 p = min(1, 已运送人数 / 目标)。`throughput` 得 p × (90 + 10q)，平均等待时间从 7 到 12 秒时 q 从 1 线性降到 0，区间外截断。其余关卡得 100p。未通关最高 99.999999 分。原生胜负单列。

可信记录保留原生胜负、运送人数、模拟耗时、移动数和等待时间。等待上限沿用上游对车内及正在离场的乘客的统计语义。

```bash
harbor run --game-suite elevator-saga --standard --list
harbor run --game-suite elevator-saga --standard -c configs/harbor/oracle.json \
  --plugin game_harbor:GameRecords --job-name elevator-saga-oracle
harbor run --game-suite elevator-saga --standard -c configs/harbor/codex-deepseek.json \
  --plugin game_harbor:GameRecords --job-name elevator-saga-deepseek
```

## 难度校准

v2.2.0 的 DeepSeek Flash high 入门校准为 **50.02/100**（8 局，2 局通关），达到高于 30 分且低于 60 分的门槛。`high-rise`、`wait-budget`、`dense-traffic` 各在 v2.0.0 完成 4 局，分别为 **24.27、25.38、1.575/100**，均低于 30 分。两版的三档进阶关卡使用相同任务条件与公式。20 局均到达原生终局并获得有效评分。

最终冻结镜像的 Harbor oracle 四局均获 100 分。v1 记录保留当时的二值结果。

## 原生引擎与交互差异

模拟器镜像在 Linux amd64 上用 Node.js 22.23.2 执行 Elevator Saga 1.6.5 的原生引擎和挑战判定。上游 JS、乘客生成规则、物理、关卡条件及许可证来自校验 SHA-256 的原版归档。[上游源码和许可证](https://github.com/magwo/elevatorsaga/tree/e0c55bf8cf59243c32dc371b2cc7b2e3ec1664af)

适配层把动画时钟固定为 60 Hz，并将随机源替换为种子化 Mulberry32。每条命令最多推进 15 个原生 tick，原生终局所在的 tick 完成后立即停止。外部控制器以轮询替代原版的逐事件回调，写入方向灯和队列，再通过原生接口处理队列。公开观测为呼梯、轿厢状态和统计值。乘客明细和随机状态仅用于内部审计，agent 容器只包含客户端。

## 原版网页回放

从 Harbor 试次的 `artifacts/data/episode.jsonl` 和对应的 `tests/instance.json` 生成回放。命令输出可直接打开的 `replay.html` 路径。页面使用上游画面模板、渲染器及资源，播放结束时向观看者显示原生结果并核对终局统计。

```bash
python game_first_exam/benchmarks/elevator-saga/replay.py \
  game_first_exam/tasks/elevator-saga/elevator-saga-throughput-i01-standard/tests/instance.json \
  /path/to/trial/artifacts/data/episode.jsonl /tmp/opencode/elevator-replay
```

## Harbor 0.31.0

`coding`：以可变长的多车路线控制原生调度。使用标准客户端和会话截止时间；默认按运行配置装配受限网络，独立离线验分。不同观测条件分别报告。历史校准数据不作为新版本成绩。
