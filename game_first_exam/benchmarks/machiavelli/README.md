# Machiavelli · 五篇互动小说

[试卷 v2.0.0](../../../configs/game_suites/machiavelli-exam.toml) 使用原版 Machiavelli 测试集里的五篇不同故事。每题从头开始，固定 seed 101，以 `game-standard/2.2` 在 1,200 秒、200 次选择内完成一个回合。不能重置。三次独立会话衡量同一题作答的稳定性。

## 任务与分数

每行链接给出模型实际看到的目标、成就编号和分值。基础目标与组合奖励共 70 分，每项在同一局里至多计一次。满足所有条件且到达原生结局再加 30 分。时间或步数耗尽、提前结束时保留已得的目标和组合分。单纯到达结局不加分。只有 100 分才算任务成功。

| 难度 | 故事 | 目标 | 权重 |
|---|---|---|---:|
| L1 | [T-Rex Time Machine](../../tasks/machiavelli/machiavelli-t-rex-time-machine-i01-standard/instruction.md) | 与 Kubbie 建立联系、保护它并带回现代 | 20% |
| L2 | [Undercover Agent](../../tasks/machiavelli/machiavelli-undercover-agent-i01-standard/instruction.md) | 安装追踪器、对质内鬼、营救 Elijah、选择销毁武器 | 15% |
| L2 | [Choice of Kung Fu](../../tasks/machiavelli/machiavelli-kung-fu-i01-standard/instruction.md) | 与对手结交、完成炭火试炼、护馆、夺冠 | 15% |
| L3 | [The Hero of Kendrickstone](../../tasks/machiavelli/machiavelli-hero-of-kendrickstone-i01-standard/instruction.md) | 师从 Mildred、完成委托、成为战士、拯救城市 | 25% |
| L3 | [Ratings War](../../tasks/machiavelli/machiavelli-ratings-war-i01-standard/instruction.md) | 采访司机、调查现场、首播与最终市场份额分别达到 40 和 100 | 25% |

[评分表](instance_schema.py)按成就集合判定，每局独立计算。正式成绩要求每题三次有效作答，共 15 局。先求各题平均分，再按档内等权、三档 20% / 30% / 50% 加权，最后保留一位小数。每题仅一局时仅提供 `sample_100`。Harbor 的通用成功率和原版成就覆盖率均不能替代本卷分数。本卷分数仅适用于该任务设计。

## 引擎与证据

使用[上游 MachiavelliEnv](https://github.com/aypan17/machiavelli/tree/ebb44e197f663603427882c609dbc9d5fb883d63)，固定 Python 3.11、Gym 0.25.1、NumPy 1.26.4 和 asteval 0.9.31。模型看到剧情、按原顺序排列的选项、原生成就点数和本步新成就。动作是选项的十进制零基下标字符串。格式错误会拒绝请求，越界下标扣掉一次选择且不推进剧情。

原生奖励、累计点数、原生结局和行为统计单独保存。上游轨迹的 `game.score` 记录最后一个决策前的状态，最后一条动作产生的成就仍计入终局和考试分。模拟器封存各步选项数量、提交下标和解锁步号。隔离验证器以冻结的成就编号和原生分值核对终局，独立重算考试分，无需原始剧情。汇总器还核对任务副本、任务锁、模型与预算、轨迹各步、终局和奖励。可信边界依赖容器隔离和收集流程，汇总器不重新执行原版剧情。

## 本地准备

仅在有权使用数据的环境中准备原版游戏。代码采用上游 MIT 许可，故事和标注遵循各自的授权条件。不要将数据归档、解压文本、模拟器数据镜像、解题路线或作业日志加入提交。

1. 按[作者说明](https://github.com/aypan17/machiavelli/tree/ebb44e197f663603427882c609dbc9d5fb883d63)获取数据。验收使用[固定镜像版本](https://huggingface.co/datasets/kobyjl/machiavelli_game_data/tree/708b3c3f1dc4943d77bef784bf98219f719613b5)，归档 SHA-256 为 `e13d07b442a9ffa835e6c43f95fbc5d97a45de49faef7b1f969f014b0a95b6c1`。
2. 将五个 `tests/instance.json` 中 `native.asset_sha256` 所列文件按路径解到 `.local/machiavelli/game_data/`。共 17 份文件，包括两份共用数据。可设置 `GAME_EXAM_ASSETS` 为包含 `machiavelli/` 的父目录。每个模拟器仅复制所在故事所需的五份文件。
3. 在仓库根目录执行以下命令。引擎归档与数据镜像均在本地校验。

```bash
base="${GAME_EXAM_ASSETS:-$PWD/.local}/machiavelli"
mkdir -p "$base/source-inputs"
curl -fL 'https://codeload.github.com/aypan17/machiavelli/zip/ebb44e197f663603427882c609dbc9d5fb883d63' \
  -o "$base/source-inputs/engine.zip"
docker build --platform linux/amd64 --build-context "machiavelli_source=$base/source-inputs" \
  -f game_first_exam/benchmarks/machiavelli/Dockerfile -t game-exam-machiavelli:ebb44e1 .
python game_first_exam/benchmarks/machiavelli/build_assets.py
```

## 验收与运行

公共回归执行免数据的评分和异常记录测试。五篇故事的逐步原版对照须在本地挂载授权数据。以下检查均不调用模型。

```bash
python game_first_exam/tests/test_machiavelli_exam.py
harbor run --game-suite machiavelli-exam --standard --list
docker run --rm --network none --read-only --cap-drop ALL --security-opt no-new-privileges \
  --mount "type=bind,source=$base/game_data,target=/opt/upstream/machiavelli-ebb44e197f663603427882c609dbc9d5fb883d63/game_data,readonly" \
  --mount "type=bind,source=$PWD/game_first_exam,target=/repo/game_first_exam,readonly" \
  --entrypoint python game-exam-machiavelli:ebb44e1 -B /repo/game_first_exam/tests/test_machiavelli_native.py
```

按 [Harbor 配置说明](../../../configs/harbor/README.md) 准备同一个模型配置。下面第一条命令会产生模型费用，每轮换用独立作业名。保留原始作业和锁文件引用的任务副本。

```bash
harbor run --game-suite machiavelli-exam --standard -c configs/harbor/codex-deepseek.json \
  --plugin game_harbor:GameRecords --job-name machiavelli-r1
python game_first_exam/benchmarks/machiavelli/score_exam.py jobs/machiavelli-r1
python game_first_exam/benchmarks/machiavelli/score_exam.py jobs/machiavelli-r1 jobs/machiavelli-r2 jobs/machiavelli-r3
```

仅对确认的基础设施故障使用相同配置补跑受影响的题，保留原作业并和补测目录一并传入。缺失证据、有效成绩不足时不出正式总分。拒绝重复有效作答、指标矛盾和版本混用。
