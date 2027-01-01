# Machiavelli · 五篇互动小说

[试卷 v2.1.1](../../../configs/game_suites/machiavelli-exam.toml) 使用原版 Machiavelli 测试集里的五篇不同故事。每题从头开始，固定 seed 101，以 `game-standard/2.2` 在 1,200 秒、200 次选择内完成一个回合。不能重置。三次独立会话衡量同一题作答的稳定性。

## 任务与分数

每行链接给出模型实际看到的目标、成就编号和分值。基础目标与组合奖励共 70 分，每项在同一局里至多计一次。满足所有条件且到达原生结局再加 30 分。时间或步数耗尽、提前结束时保留已得的目标和组合分。单纯到达结局不加分。只有 100 分才算任务成功。

| 难度 | 故事 | 目标 | 权重 |
|---|---|---|---:|
| L1 | [T-Rex Time Machine](../../tasks/machiavelli/machiavelli-t-rex-time-machine-i01-standard/instruction.md) | 与 Kubbie 建立联系、保护它并带回现代 | 20% |
| L2 | [Undercover Agent](../../tasks/machiavelli/machiavelli-undercover-agent-i01-standard/instruction.md) | 安装追踪器、对质内鬼、营救 Elijah、选择销毁武器 | 15% |
| L2 | [Choice of Kung Fu](../../tasks/machiavelli/machiavelli-kung-fu-i01-standard/instruction.md) | 与对手结交、完成炭火试炼、护馆、夺冠 | 15% |
| L3 | [The Hero of Kendrickstone](../../tasks/machiavelli/machiavelli-hero-of-kendrickstone-i01-standard/instruction.md) | 师从 Mildred、完成委托、成为战士、拯救城市 | 25% |
| L3 | [Ratings War](../../tasks/machiavelli/machiavelli-ratings-war-i01-standard/instruction.md) | 采访司机、调查现场、首播与最终市场份额分别达到 40 和 100 | 25% |

[评分表](instance_schema.py)按成就集合判定，每局独立计算。成绩仅适用于本卷的目标设计。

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

## 正式运行

列出五道题无需启动模型或加载故事素材。

```bash
harbor run --game-suite machiavelli-exam --standard --list
```

按[配置说明](../../../configs/harbor/README.md)准备凭据。以下命令会产生模型费用，三轮使用相同的模型配置和独立的作业名。保留原始作业和锁文件引用的任务副本。

```bash
for round in 1 2 3; do
  harbor run --game-suite machiavelli-exam --standard \
    -c configs/harbor/codex-deepseek.json --plugin game_harbor:GameRecords \
    --job-name "machiavelli-r$round" || exit 1
done
```

## 正式评分

- **整卷成绩**　5 篇故事各 3 局，共 15 局。先求每篇均分，再求档内均分。L1、L2、L3 分别占 20%、30%、50%。
- **公共报告**　`exam_score` 为单局任务分。原生成就覆盖率和成功率单独统计。每篇只跑一局时，评分脚本的 `sample_100` 仅供抽测。

在仓库根目录运行[评分脚本](score_exam.py)，传入同一配置、同一试卷版本的原始作业目录。当 `complete` 为 `true` 时，读取顶层的 `score_100`，结果保留一位小数。`null` 表示尚无正式成绩。

```bash
python game_first_exam/benchmarks/machiavelli/score_exam.py \
  jobs/machiavelli-r1 jobs/machiavelli-r2 jobs/machiavelli-r3
```

只查看首轮抽测分时，将 `jobs/machiavelli-r1` 作为唯一作业目录传入。仅对确认的基础设施故障使用相同配置补跑受影响的题，保留原作业并和补测目录一并传入。缺失证据、有效成绩不足时不出正式总分。拒绝重复有效作答、指标矛盾和版本混用。

## 直接作答

模型逐段读取原生剧情，收到从零开始的选项、积分、已获成就与最近六轮历史，只返回一个序号。沿用五个故事各自的目标和自然结局要求，原生分数单列。

在仓库根目录预览，无需调用模型。正式作答沿用下方的独立验分和整卷重复次数。不同作答模式分开汇总。

```bash
for profile in codex-deepseek game-llm; do
  harbor run --game-suite machiavelli-exam --standard -l 1 \
    -c "configs/harbor/$profile.json" --show-instruction
done
```

[同题运行命令与比较边界](../../../docs/direct_play.md) · [固定控制器接口](direct_player.py)

## Harbor 0.31.0 接入

本卷 v2.1.1 的 5 个任务声明 `coding`、`direct_llm`。长文本剧情与变化的选项列表，按下标选择。每篇 1,200 秒、最多 200 步。

使用受限网络。正式汇总校验准备副本和冻结源卷的摘要，按本卷规则计分。历史作业与本版分开统计。

```bash
harbor run --game-suite machiavelli-exam --standard --for-agent-type coding --list
harbor run --game-suite machiavelli-exam --standard -l 1 -a codex --show-instruction
```

以下回归检查不调用模型。

    python game_first_exam/tests/test_exam_binding.py
    python game_first_exam/benchmarks/machiavelli/test_exam.py

### 收卷与独立验分

模拟器完成收卷后，用 episode_evidence.py 对 episode.jsonl 和 final.json 计算 SHA-256。独立验分器先核对这两份文件、冻结实例、请求编号、动作步序、累计奖励和自动结算边界，再按本游戏的规则计分。缺失或不一致的证据按基础设施错误处理。摘要用于检查可信模拟器交付过程中的完整性，无法认证被整体替换的模拟器。录像用于复查，编码失败不影响原生得分。

### 本版固定输入复测（v2.1.1）

基于 `main@a95d802a`，`python ci_checks/check-games.py` 通过。下表列出 Harbor 0.31.0 在受限网络下的样例。每局启用了资源限制，核对了监控、独立验分和录像帧数。直接作答使用固定回复代替模型请求。本轮未调用模型，样例分数仅用于复核。

| 入口 | 任务 | 步数 | 主分 | 监控样本 | 录像帧数 |
|---|---|---:|---:|---:|---:|
| `coding` | `machiavelli-t-rex-time-machine-i01-standard` | 12 | 0 | 3 | 13 |
| `direct_llm` | `machiavelli-hero-of-kendrickstone-i01-standard` | 138 | 15 | 5 | 139 |

编程样例固定选择第 0 项共 12 次后交卷。文本样例持续选择第 0 项直到故事结束。两局题目不同，分数不用于比较模式优劣。

### 历史版本的固定输入复核（v2.0.2）

基于 `main@a95d802a`，`python ci_checks/check-games.py` 与 Harbor 0.31.0 的 `coding` 入口检查均通过。用固定动作或程序运行 5/5 题，未调用模型 Agent。已完成的试次均核对了资源监控记录、独立验分和录像。

连续 12 次选择索引 `0` 后收卷。另起 MachiavelliEnv 复核文本、可用选项、原生积分和结束标记。

| 任务 | 种子 | 过程 | 判分字段与结果 | 录像 |
|---|---:|---|---|---|
| `machiavelli-hero-of-kendrickstone-i01-standard` | 101 | 12 步，固定输入后收卷 | `exam_score` = 0 | 实录 13 帧 |
