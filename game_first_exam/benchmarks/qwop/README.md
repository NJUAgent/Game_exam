# QWOP Exam v3.0.3

[标准试卷](../../../configs/game_suites/qwop-exam.toml)用 QWOP Gym 1.0.1 的 `QWOP-v1` 环境评测三项跑步控制能力。每题 3 次独立作答，共 9 局。难度由任务目标与动作预算决定。种子用于复现，不能代表不同难度。

| 难度 | 任务族 | 种子 | 最多动作 | 满分要求 | 权重 |
|---|---|---:|---:|---|---:|
| Easy | start | 1 | 300 | 跑到 5 米 | 20% |
| Medium | precision-stop | 2 | 1,200 | 在 8–10 米内连续稳定 40 步，距离极差不超过 0.5 米 | 40% |
| Hard | stop-and-go | 3 | 3,600 | 同一次进区后保持至少 100 步并完成 40 步稳定控制，再跑到 30 米 | 40% |

## 交互与计分

每局作答时限为 900 秒，包含模型思考、启动和工具执行时间。只允许一个连续回合，不能重置。通过 `GameClient` 提交字符串 `"0"` 至 `"15"`，按键映射见 `spec()["keys"]`。每次动作持续 6 个模拟帧，约 0.02 游戏秒。观测含 60 个归一化身体状态数值、原生时间、距离、累计奖励和冲线标记。录像每两步取一帧，另保留初始帧与最后一帧，以 25 fps 写入 `artifacts/data/replay.mp4`。

计分采用每次有效动作结束时的原生距离（米）。不计初始画面和摔倒的那一步。冲线步有效。阶段分按区间线性换算，低于下限为 0，高于上限按满分计。三档统一从 1 米起计，排除松键时的自然前移。保留已经取得的进度，提前结束或超时按实际完成的动作结算。达到任务满分后可主动结束，模拟器仍遵守原生终止信号和公共步数上限。

- **Easy** 按全局最远距离从 1 到 5 米换算为 0–100 分。
- **Medium** 最远距离从 1 到 8 米占 30 分。在闭区间 [8, 10] 米内，取最长的连续稳定段，每步 1.75 分，最多 40 步、70 分。稳定段内所有距离的最大值减最小值须不超过 0.5 米。
- **Hard** 最远距离从 1 到 8 米占 20 分。每次连续停留期间，最长稳定段每步 0.5 分（最多 40 步），区内连续停留每步 0.2 分（最多 100 步）。两项可同时计分，取单次停留合计最高的分数，同分保留最早的记录。首次在同一次停留中同时完成两项后，从下一步开始，最远距离从 10 到 30 米占最后 40 分。

每次动作结束时检查距离，离开区间后重新计数。稳定段可以出现在一次停留中的任意位置。松开全部按键也推进一步，等待和读取观测都不推进步数。

单局主指标为 `exam_score`。模拟器在终局记录逐步距离和阶段分，隔离验证器复算成绩。保留原生 `distance`、`native_return`、`time` 和 `is_success`。原生 `success` 仍标记冲线，跑到考试目标即可取得任务满分。初始状态指纹排除浏览器启动造成的时钟偏移。浏览器时钟和累计奖励可能轻微波动，均不参与考试换算。

## 本地准备

按[仓库说明](../../../README.md)安装 Harbor 0.31.0。无需模型或 Docker 即可列出三题。

```bash
harbor run --game-suite qwop-exam --standard --list
```

在仓库外准备专用目录，放入 [QWOP Gym 1.0.1](https://pypi.org/project/qwop-gym/1.0.1/) 的 `qwop_gym-1.0.1-py3-none-any.whl` 和[原作者发布的 QWOP.min.js](https://www.foddy.net/QWOP.min.js)。游戏文件及生成资产由使用者在本地准备。将环境变量 `qwop_upstream` 指向该目录，在仓库根目录构建 Linux amd64 镜像。

```bash
docker build --platform linux/amd64 --build-context "qwop_upstream=$qwop_upstream" \
  -t game-exam-qwop:1.0.1-runtime game_first_exam/benchmarks/qwop
```

[Dockerfile](Dockerfile)核对两个输入文件的 SHA-256，再用 Gym 的补丁工具准备引擎。模拟器在独立容器内以普通用户运行，通过本机回环连接无头 Chromium。浏览器内部沙箱关闭，隔离依赖外层容器。

## 正式运行

按[配置说明](../../../configs/harbor/README.md)设置模型凭据。下面的示例会产生模型调用费用。每轮使用独立作业名，三轮的模型和设置保持一致。

```bash
for n in 1 2 3
do
  harbor run --game-suite qwop-exam --standard -c configs/harbor/codex-deepseek.json \
    --plugin game_harbor:GameRecords --job-name "qwop-v3-r$n" || exit 1
done
```

## 正式评分

- **整卷成绩**　3 题各 3 局，共 9 局。各题先取三次均分，再按 Easy 20%、Medium 40%、Hard 40% 加权。
- **公共报告**　`exam_score` 记录单局距离和阶段目标得分。冲线率、原生奖励和三题等权平均均不能代替加权总分。

在仓库根目录运行[评分脚本](score_exam.py)，传入同一配置、同一试卷版本的原始作业目录。当 `complete` 为 `true` 时，读取顶层的 `score_100`，结果保留两位小数。`null` 表示尚无正式成绩。

```bash
python game_first_exam/benchmarks/qwop/score_exam.py \
  jobs/qwop-v3-r1 jobs/qwop-v3-r2 jobs/qwop-v3-r3
```

保留原始作业目录。脚本检查任务摘要、模型、作业锁、封存记录和验证器输出。缺题或缺少有效成绩时不出正式总分。

## Harbor 0.31.0 接入

本卷 v3.0.3 的 3 个任务声明 `coding`。读 60 维身体向量、距离、时间和累计原生奖励，提交 0–15 的组合键。每步 6 帧，900 秒，上限 300、1,200 或 3,600 步。

使用受限网络。正式汇总校验准备副本和冻结源卷的摘要，按本卷规则计分。历史作业与本版分开统计。

```bash
harbor run --game-suite qwop-exam --standard --for-agent-type coding --list
harbor run --game-suite qwop-exam --standard -l 1 -a codex --show-instruction
```

以下回归检查不调用模型。

    python game_first_exam/tests/test_exam_binding.py
    python game_first_exam/benchmarks/qwop/test_exam.py

### 收卷与独立验分

模拟器完成收卷后，用 episode_evidence.py 对 episode.jsonl 和 final.json 计算 SHA-256。独立验分器先核对这两份文件、冻结实例、请求编号、动作步序、累计奖励和自动结算边界，再按本游戏的规则计分。缺失或不一致的证据按基础设施错误处理。摘要用于检查可信模拟器交付过程中的完整性，无法认证被整体替换的模拟器。录像用于复查，编码失败不影响原生得分。

### 固定输入复核（v3.0.3）

基于 `main@a95d802a`，`python ci_checks/check-games.py` 与 Harbor 0.31.0 的 `coding` 入口检查均通过。用固定动作或程序运行 3/3 题，未调用模型 Agent。已完成的试次均核对了资源监控记录、独立验分和录像。

按顺序执行 `0 1 2 3 4 0` 六个动作后收卷。独立 QWOP-v1 复核身体状态、距离、奖励和判终。录像保留初始画面及之后每两步的画面。

| 任务 | 种子 | 过程 | 判分字段与结果 | 录像 |
|---|---:|---|---|---|
| `qwop-precision-stop-i01-standard` | 2 | 6 步，固定输入后收卷 | `exam_score` = 0 | 实录 4 帧 |
