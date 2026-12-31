# Screeps

[screeps-exam](../../../configs/game_suites/screeps-exam.toml) v6.0.3 共 9 题，每题 3 局。每轮每题一次，三轮共 27 局。每局是一个独立的 900 秒会话，按原生 tick 推进。出生点位于 (25, 25)，控制器从 1 级开始。两名工人合计贡献 200 点升级时控制器达到 2 级，当步立即结束，不能补交。用尽步数、到时或提前结束时按当时状态计分。

## 任务和权重

数对表示 A、B 各自的最低要求。所有 O3 题均须在第 299 步结束前交满两人的配额，并满足表中阶段要求。道路只计新完成的工程量，终局须全部修完。

| 组别 | 地图 | 步数上限 | 最低交付 | 最低升级 | 道路工程量 | 第 299 步额外要求 |
|---|---|---:|---|---|---:|---|
| O1 扩员 15% | S2-1 | 315 | 合计 100 | 50 / 50 | — | — |
| | S2-3 | 300 | 合计 100 | 50 / 50 | — | — |
| | E4 | 338 | 合计 100 | 50 / 50 | — | — |
| O2 分工运输 35% | S3-1 | 378 | 按任务 | 按任务 | — | — |
| | S3-2 | 367 | 50 / 100 | 120 / 60 | — | — |
| | C4 | 410 | 50 / 125 | 50 / 50 | — | — |
| O3 资源分配 50% | A4 | 407 | 50 / 100 | 120 / 70 | 100 | 修路 100，升级 70 / 20 |
| | B4 | 453 | 100 / 50 | 70 / 120 | 150 | 修路 150，B 升级 50 |
| | D4-1 | 450 | 75 / 75 | 按任务 | 200 | 按任务 |
| | D4-2 | 420 | 75 / 75 | 按任务 | 200 | 按任务 |
| | D4-3 | 460 | 75 / 75 | 按任务 | 250 | 按任务 |

[地图定义](instance_schema.py) 固定地形、初始资源、任务选项和步数。O1 是平地，O2 增加墙体、沼泽和个人交付下限。出生点会自行恢复能量，回送太迟可能没有接收空间。O3 增加共享矿、在建道路和补矿前的阶段检查。第 299 步封存的 `checkpoint` 包含实际交付、升级和施工数量。提前结束或未达标均失去通关奖励，后续仍可赚取进度分。

### 中途下达的任务

题面列出所有选项。S3-1 第 110 步、D4 第 180 步的响应首次在 `observation.order` 返回当局目标，此前为 `None`。已完成的工作全部计入。两题的任务序号各自独立分配。

| 任务 | S3-1 交付 | S3-1 升级 | D4 终局升级 | D4-1 阶段 | D4-2 阶段 | D4-3 阶段 |
|---|---|---|---|---|---|---|
| 1 | 100 / 50 | 50 / 135 | 110 / 80 | 修路 150，A 升 30 | 修路 200，A 升 40 | 修路 250，A 升 40 |
| 2 | 50 / 75 | 70 / 115 | 95 / 95 | 修路 200，合计升 40 | 修路 200，合计升 40 | 修路 250，合计升 40 |
| 3 | 50 / 100 | 95 / 95 | 80 / 110 | 修路 200，B 升 40 | 修路 200，B 升 30 | 修路 250，B 升 40 |

D4 三张地图共用一个题位。清单中有 11 个冻结任务包，每轮只选 9 个。正式三轮中，S3-1 和 D4 各覆盖三种任务一次，D4 三张图各用一次。每张图都单独验证了三种任务的可解性。

## 操作与计分

[team.js](team.js) 每步分别执行出生点、A 和 B 的一条命令。O1、O2 有 147 种组合。O3 额外支持 `to-shared`、`harvest-shared`、`to-site`、`build`，共 363 种组合。各题的 `instruction.md` 说明公开状态和动作。

单局得分为 `0.75 × (25 U + 75 min(U, D, P, Q, R)) + 25 × success`，各比率上限为 1。

- U 为控制器进度除以 200，达到 2 级后为 1。
- D 在 O1 为交付总量除以 100，在 O2、O3 取两人各自交付达标比例的较小值。
- P、Q 为两名工人各自的升级达标比例。仅剩一点且同一步升级时优先记给 A。
- R 在 O3 为新增道路进度除以开局剩余工程量，其他组为 1。
- 只有达到 2 级且满足全部终局和阶段条件，`success` 才为 1。提前结束也按事先分配的目标计算进度。

原生引擎读回工人消耗、控制器进度和施工对象。被动恢复、失败命令和升级溢出均不计贡献。通关奖励单次结算。不同版本的成绩单独保留。

## 隔离和运行

环境使用 [Screeps Server Mockup 703645f](https://github.com/screepers/screeps-server-mockup/tree/703645f408dbe770cbe8cb640c5ed8995f5e1c44) 的离线设施、上游 npm 锁文件、Node 22.22.2 和 Screeps 4.3.0。Mockup 使用 MIT，Screeps 引擎使用 ISC。无需 Steam 或线上游戏服务器。

在仓库根目录检查全部 11 个任务包。首次运行前按第二条命令构建原生模拟器依赖。

```bash
python scripts/run_games.py --suite screeps-exam --validate-only
docker build -f game_first_exam/benchmarks/screeps/Dockerfile.runtime -t game-tests:screeps .
```

[开考脚本](run_exam.py) 在仓库外生成私有排期，独立打乱两题的任务和 D4 地图顺序。开考前留存输出的带随机盐排期摘要。各模型复用同一份排期，独立作业目录。仅对应的模拟器服务通过 Compose 获取本局分配。智能体只使用公开客户端和模拟器接口，不挂载排期、宿主仓库、验题脚本、旧局或评分记录。验证器独立运行且断网。模拟器的实时录像仅绘制公开观察。未使用排期的直接启动只适合练习或开发，不能计入正式卷。

```bash
S=game_first_exam/benchmarks/screeps
PLAN="$HOME/screeps-v6-private.json"
python "$S/run_exam.py" --plan "$PLAN" --create
python "$S/run_exam.py" --plan "$PLAN" --round 1 -- --list
```

以下示例会调用模型。按 [Harbor 配置说明](../../../configs/harbor/README.md) 配置凭据，保留整个作业目录。

```bash
for r in 1 2 3
do
  python "$S/run_exam.py" --plan "$PLAN" --round "$r" -- -c configs/harbor/codex-deepseek.json --job-name "screeps-r$r"
done
```

## 正式评分

- **整卷成绩**　每轮按同一份排期选择 9 个题位，3 轮共 27 局。每题取三次均分，再对组内三题求平均。O1、O2、O3 分别占 15%、35%、50%。
- **公共报告**　`objective_fraction` 是 0 到 1 的单局进度指标。公共报告的宏平均不含整卷权重。请用开考时的私有排期核对轮次和抽题。

在仓库根目录运行[评分脚本](score_exam.py)，`PLAN` 指向开考时保存的原排期。当 `complete` 为 `true` 时，读取顶层的 `score_100`，结果保留一位小数。`null` 表示尚无正式成绩。

```bash
PLAN="$HOME/screeps-v6-private.json"
python game_first_exam/benchmarks/screeps/score_exam.py \
  --plan "$PLAN" jobs/screeps-r1 jobs/screeps-r2 jobs/screeps-r3
```

评分脚本校验任务摘要、模型配置、排期和轮次，逐步核对 `room.jsonl` 和 `episode.jsonl` 的状态摘要、任务下达时点、第 299 步计数以及 `final.json` 和验证器记录。原生证据缺失、提前下达或错用任务均不计入有效样本。单独的视频文件不参与验分。

`questions` 和 `families` 给出观测均分、有效数、通关数和成功率。`missing_rounds` 列出待补轮次，`excluded` 列出无效或缺失的记录。如需补测，仅在对应轮次加 `--only <任务包名>`，置于 `--` 前，给作业取新名称。保留原作业并把补测目录追加到验分命令。有效的失败和超时均占用该题该轮名额，重复有效结果会被拒绝。

## Harbor 0.31.0 接入

本卷 v6.0.3 的 11 个任务声明 `coding`。每个 tick 组合多个单位命令，900 秒。各图动作上限不同，含第 299 步阶段约束。

使用受限网络。正式汇总校验准备副本和冻结源卷的摘要，按本卷规则计分。历史作业与本版分开统计。

```bash
harbor run --game-suite screeps-exam --standard --for-agent-type coding --list
harbor run --game-suite screeps-exam --standard -l 1 -a codex --show-instruction
```

以下回归检查不调用模型。

    python game_first_exam/tests/test_exam_binding.py
    python game_first_exam/benchmarks/screeps/test_exam.py

### 收卷与独立验分

模拟器完成收卷后，用 episode_evidence.py 对 episode.jsonl 和 final.json 计算 SHA-256。独立验分器先核对这两份文件、冻结实例、请求编号、动作步序、累计奖励和自动结算边界，再按本游戏的规则计分。缺失或不一致的证据按基础设施错误处理。摘要用于检查可信模拟器交付过程中的完整性，无法认证被整体替换的模拟器。录像用于复查，编码失败不影响原生得分。

原生回放在独立验分完成后离线生成。301 步样例在双核 CPU 上连同验分约需 207 秒。最长题目为 460 步，回放预算为 420 秒，验分总上限为 480 秒。玩家决策时间、原生 tick 和分数不变。回放超时会记录退出码，并保留模拟器已录制的视频。

### 固定输入复核（v6.0.3）

基于 `main@a95d802a`，`python ci_checks/check-games.py` 与 Harbor 0.31.0 的 `coding` 入口检查均通过。用固定动作或程序运行 11/11 题，未调用模型 Agent。已完成的试次均核对了资源监控记录、独立验分和录像。

先执行 `spawn-A wait wait` 和 `wait to-source wait`，随后等待至步限。用实际订单独立重放原生引擎，逐 tick 核对状态和回报。11 题均有实录和原生回放，其中一题用同一份封存轨迹重新渲染后通过。

| 任务 | 种子 | 过程 | 判分字段与结果 | 录像 |
|---|---:|---|---|---|
| `screeps-allocate-i01-standard` | 0 | 407 步，达到步限 | `objective_fraction` = 0 | 实录 408 帧、验分回放 408 帧 |

本地有 5 题出现监控采样时间戳回拨，按记录顺序核对了样本数和容器配额。
