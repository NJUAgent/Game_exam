# Little Alchemy 2

[标准试卷 v3.1.1](../../../configs/game_suites/little-alchemy2-exam.toml) 使用 [LLMs-Exploration 固定源码](https://github.com/Louanna1208/LLMs-Exploration/tree/d6a685c8219ef5cbe01fe83939fcfba05f064397) 的 `Game` 规则和作者发布的 [OSF 数据](https://osf.io/9swmp/)。原实验的自由探索任务保留在 L1。L2、L3 是本项目设计的定向任务，不能与原研究成绩直接比较。

## 任务和计分

每道题从水、火、土、空气开始，seed 固定为 0，墙钟上限 600 秒，无重置。每局按实际终局计分，正常超时保留已得分。

| 档位 | 题目 | 步数 | 单局分值 | 整卷权重 |
|---|---|---:|---|---:|
| L1 | Free Exploration | 100 | 库存新增种数 × 1.25，80 种封顶 | 20% |
| L2 | Glass Workshop | 60 | glass 10，hourglass 20，mirror 30，telescope 40 | 15% |
| L2 | Town Development | 60 | house 10，city 20，factory 30，skyscraper 40 | 15% |
| L3 | Farm to Table | 100 | field 10，wheat 15，bread 20，cheese 20，sandwich 35 | 25% |
| L3 | Moon Mission | 100 | moon 10，rocket 15，space station 20，astronaut 20，moon rover 35 | 25% |

目标可按任意顺序取得，每种计一次，无关元素和剩余预算不加分。全部目标达成时自动结束。L1 仍可探索至步数上限，初始四种不计，自动解锁计入。各题的主指标 `points` 为百分制，`success` 表示满分。原始 `return` 在 L1 为新增种数，在 L2 和 L3 为已取得的目标分。所有任务保留 `discoveries`、`inventory` 和 `achieved`。请使用本套评分脚本计算整卷，不用二元通关率代替百分制。

## 规则边界

- 公开观测为库存、尝试数和上次反馈。客户端提供步数、剩余时间与动作格式。选手可编程连续尝试。禁止查询配方、现成答案或跨局共享记录。熟悉原作仍可能影响成绩。
- 只载入固定实验源码中初始化、组合和里程碑方法。与原研究脚本相比，未拥有的元素不允许直接查询，格式合法的此类请求会消耗一次尝试。相同配方可以按固定顺序发现不同结果。相同请求 ID 与相同内容的重发不额外执行。
- 与研究脚本一致，库存达到 50 和 100 后，下一次接受组合时先解锁尚未拥有的 metal 和 time。last.next_unlocks 预告下一次决策可用的材料，已结算库存和分数不提前变化。末步、超时或主动结束均不追加解锁。100 次最多新增 102 种。目标题的满分终止由本套适配器实现。
- 验证器在独立断网环境核对冻结实例与封存终局，从最终库存重算分值。汇总脚本检查任务副本、任务锁、模型配置、轨迹首尾和奖励，依赖可信模拟器及收集流程。验证器不加载配方。

## 准备模拟器

在仓库根目录执行 `harbor run --game-suite little-alchemy2-exam --standard --list` 可以查看五道题，无需素材或模型密钥。

实际运行前，请在获授权的本机准备三份输入。基础镜像使用项目锁定的 Python 依赖。素材镜像只从本地素材目录复制这三份文件，构建模拟器和每次启动时都会核对摘要。请勿发布素材镜像，或将素材复制到仓库、选手容器和验证器中。源码与数据各自保留原有权利。

```bash
python game_first_exam/benchmarks/little_alchemy2/prepare_assets.py .local/little-alchemy2
docker build -f game_first_exam/benchmarks/little_alchemy2/Dockerfile.base -t game-exam-local:little-alchemy2-base-d6a685c .
docker build --network none -f game_first_exam/benchmarks/little_alchemy2/Dockerfile.assets -t game-exam-local:little-alchemy2-assets-d6a685c .local/little-alchemy2
```

## 正式运行

以下命令会调用已配置的模型。按[项目说明](../../../README.md)设置凭据，保留完整 Harbor 作业和锁中引用的准备副本。

```bash
harbor run --game-suite little-alchemy2-exam --standard -c configs/harbor/codex-deepseek.json -k 3 --job-name alchemy-three
```

## 正式评分

- **整卷成绩**　5 题各独立作答 3 次，共 15 局。先求每题均分，再求档内均分。L1、L2、L3 分别占 20%、30%、50%。
- **公共报告**　`points` 是单局百分制分数。`GameRecords` 每题只支持一次作答，使用 `-k 3` 时省略该插件。每题仅一局时，评分脚本的 `sample_100` 仅供抽测。

在仓库根目录运行[评分脚本](score_exam.py)，传入同一配置、同一试卷版本的原始作业目录。当 `complete` 为 `true` 时，读取顶层的 `score_100`，结果保留一位小数。`null` 表示尚无正式成绩。

```bash
python game_first_exam/benchmarks/little_alchemy2/score_exam.py jobs/alchemy-three
```

也可用 `-k 1` 和不同作业名分三轮运行，评分时一次传入所有作业目录。仅可对明确的基础设施故障按相同配置补跑，保留原记录并一并传入。缺失证据会阻止整卷出分，重复有效作答、证据矛盾或版本混用会报错。

## 直接作答

直接文本模型从同一初始库存开始，每次选择一对元素。输入包括任务目标、当前库存、已试元素对及公开反馈。自动解锁、重复配方、步数与原题计分规则一致。

在仓库根目录预览，无需调用模型。正式作答沿用下方的独立验分和整卷重复次数。不同作答模式分开汇总。

```bash
for profile in codex-deepseek game-llm; do
  harbor run --game-suite little-alchemy2-exam --standard -l 1 \
    -c "configs/harbor/$profile.json" --show-instruction
done
```

[同题运行命令与比较边界](../../../docs/direct_play.md) · [固定控制器接口](direct_player.py)

## Harbor 0.31.0 接入

本卷 v3.1.1 的 5 个任务声明 `coding`、`direct_llm`。按库存名组合两个元素，文本反馈。每题 600 秒，上限 60 或 100 步。定向任务达标提前结束。

使用受限网络。正式汇总校验准备副本和冻结源卷的摘要，按本卷规则计分。历史作业与本版分开统计。

```bash
harbor run --game-suite little-alchemy2-exam --standard --for-agent-type coding --list
harbor run --game-suite little-alchemy2-exam --standard -l 1 -a codex --show-instruction
```

以下回归检查不调用模型。

    python game_first_exam/tests/test_exam_binding.py
    python game_first_exam/benchmarks/little_alchemy2/test_exam.py

### 收卷与独立验分

模拟器完成收卷后，用 episode_evidence.py 对 episode.jsonl 和 final.json 计算 SHA-256。独立验分器先核对这两份文件、冻结实例、请求编号、动作步序、累计奖励和自动结算边界，再按本游戏的规则计分。缺失或不一致的证据按基础设施错误处理。摘要用于检查可信模拟器交付过程中的完整性，无法认证被整体替换的模拟器。录像用于复查，编码失败不影响原生得分。

### 本版固定输入复测（v3.1.1）

基于 `main@a95d802a`，`python ci_checks/check-games.py` 通过。下表列出 Harbor 0.31.0 在受限网络下的样例。每局启用了资源限制，核对了监控、独立验分和录像帧数。直接作答使用固定回复代替模型请求。本轮未调用模型，样例分数仅用于复核。

| 入口 | 任务 | 步数 | 主分 | 监控样本 | 录像帧数 |
|---|---|---:|---:|---:|---:|
| `coding` | `little-alchemy2-exploration-i01-standard` | 100 | 100 | 3 | 101 |
| `coding` | `little-alchemy2-farm-to-table-i01-standard` | 100 | 10 | 4 | 101 |
| `coding` | `little-alchemy2-moon-mission-i01-standard` | 100 | 0 | 3 | 101 |
| `direct_llm` | `little-alchemy2-exploration-i01-standard` | 6 | 5 | 3 | 7 |

三道 100 步的编程样例使用相同的固定组合序列。每一题的动作、状态指纹和奖励逐步核对，末步库存均为 100，未额外解锁 `time`。这是同条件边界回归，未取得审查方的原始动作文件。

### 历史版本的固定输入复核（v3.0.1）

基于 `main@a95d802a`，`python ci_checks/check-games.py` 与 Harbor 0.31.0 的 `coding` 入口检查均通过。用固定动作或程序运行 5/5 题，未调用模型 Agent。已完成的试次均核对了资源监控记录、独立验分和录像。

从 `water+water` 开始，按固定合成序列执行 100 步。用锁定的上游 Game 和原始数据表逐步比较。3 个百步样本末步库存均为 100，未提前加入 `time`。另测在第 100 步满足 `metal` 条件，结束时库存为 50。

| 任务 | 种子 | 过程 | 判分字段与结果 | 录像 |
|---|---:|---|---|---|
| `little-alchemy2-exploration-i01-standard` | 0 | 100 步，达到步限 | `points` = 100 | 实录 101 帧 |
