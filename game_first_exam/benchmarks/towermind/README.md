# TowerMind

[试卷 v1.4.1](../../../configs/game_suites/towermind-exam.toml) 共五个原版关卡。每关用 101、203、307、409、503 五个固定种子，各独立运行一次，共 25 局。第 4、5 关每局允许决策 3,600 秒，第 6–8 关为 2,400 秒。每局不可重置，无额外动作步数上限。完整试卷的决策预算合计 20 小时，自动结算、容器准备和验证另计。

## 任务与重复测量

编码模式下，Agent 编程操作[原生玩家界面](../../tasks/towermind/towermind-level-4-i01-standard/instruction.md)。公开观测只有当前的 512 × 512 RGB 画面。每条合法指令给出两维坐标和一个 0–11 的动作类型。读取画面不会推进游戏。

每关的五局用于观察独立会话的稳定性。种子写入原版配置，也参与实例指纹计算。对相同动作序列的本地跨种子回放中，同关的五局呈现相同的画面和生命变化。不同的指纹不能证明有不同的地图。汇总时请注明五关、每关五次。

## 结算与成绩

- 每局从 20 点基地生命开始。自然终局剩余生命乘 5 就是正式单局分数，最高 100 分。失守为 0 分。剩余至少 1 点生命算胜利。
- 提前结束控制或用尽时间时，原 Unity 进程继续执行等待动作，直到自然终局。原生中断或证据不完整时不给成绩。不能按接管时的生命提前得分。
- 原生累计奖励、到达的波次、游戏秒数、动作有效率、接管生命和自动等待步数仅供分析。原生动作统计排除等待。模拟器的 `control_end` 记录收到的停止信号，外层作业的 `harbor_timeout` 单独统计。二者可以不同。
- [隔离验证器](exam_metrics.py)核对实例摘要、终局、决策反馈、动作顺序、状态指纹、奖励和接管前后的轨迹。汇总时还核对准备好的任务、作业锁、执行配置、模型和奖励文件。验证依赖容器隔离与可信收集流程，不在评分机上重跑 Unity。

从 v1.3.3 起，在任务的 Compose 服务中指定模拟器运行于 `linux/amd64`。原关卡、种子、时限、初始指纹和按生命计分的规则均保留。请按任务摘要分别复核历史作业。

## 运行环境

The adapter uses the upstream Unity Linux x86-64 player and both official TowerMind wrappers. `SOURCE.json` pins the archive and wrapper source by commit and SHA256. The simulator extracts a private copy and applies the level and seed selected for the run, following the upstream LLM example. The level seed is passed through the game configuration. The separate ML-Agents initialization seed uses the official Python example's default. All other game settings come from the pinned archive.

Initialization resets through the TowerMind wrappers after the Gym bridge discovers its agent slots. The bridge uses the reported sensor names to route the player camera and JSON texture to the official observation wrapper. The first reset observation starts the public episode. The adapter records the first native terminal or interrupted transition and closes the episode.

The original coding profile `player-rgb-v1` exposes one cached 512×512 RGB player frame as PNG. Actions carry two coordinates in `[-3, 3]` and a native integer action type from 0 through 11 as a string, for example `"-1.5 1.2 2"`. The official wrapper handles native action mapping. For coding, the JSON state, raw step metadata, configuration, seed and fingerprints stay inside the simulator. The fingerprint covers the cached RGB pixels, JSON observation, instance identity and step outcomes.

模拟器将 ML-Agents 的 gRPC 监听端口绑定到容器内部的 IPv4 回环地址。选手通过公共 HTTP 客户端获得观测并提交动作。

固定文件镜像包含实现与依赖配置。构建模拟器时会下载并校验原版资产。运行需要支持 `linux/amd64` 的 Docker 环境。

The [exam tasks](../../tasks/towermind/) pin the initial state fingerprints, including the camera image, for all 25 level and seed combinations. Both the simulator and verifier receive these fingerprints.

## 准备与运行

使用 Python 3.12 和 Harbor 0.31.0。在仓库根目录执行以下检查，无需请求模型。

```bash
harbor run --game-suite towermind-exam --standard --list
```

以下等待基线用于检查自然终局、证据收集和计分。

```bash
harbor run --game-suite towermind-exam --standard -l 1 -c configs/harbor/oracle.json --job-name tower-wait
```

按 [Harbor 配置说明](../../../configs/harbor/README.md) 准备模型配置。下方命令会产生模型费用。保留原始作业和锁文件引用的任务目录。

```bash
harbor run --game-suite towermind-exam --standard -c configs/harbor/codex-deepseek.json --plugin game_harbor:GameRecords --job-name tower-full
```

## 正式评分

- **整卷成绩**　5 关各 5 个种子，共 25 局。每关取五局均分，五关各占 20%。每关只测种子 101 时，评分脚本的 `sample_100` 仅供抽测。
- **公共报告**　`exam_score` 取自然终局的基地生命值乘 5。25 局齐全时，逐局均分与整卷分在舍入前一致。原生累计奖励和胜率单独统计。

在仓库根目录运行[评分脚本](score_exam.py)，传入同一配置、同一试卷版本的原始作业目录。当 `complete` 为 `true` 时，读取顶层的 `score_100`，结果保留一位小数。`null` 表示尚无正式成绩。

```bash
python game_first_exam/benchmarks/towermind/score_exam.py jobs/tower-full
```

遇到确认的基础设施故障时，使用相同配置只补测受影响的任务，汇总时同时传入原作业与补测目录。有效的零分和超时结算均占用作答机会。重复有效成绩、混用版本或证据相互矛盾时拒绝汇总。缺失证据的作答列入 `unresolved`，不能靠补跑覆盖。

## 直接作答

直接文本模式读取官方玩家 JSON 传感器，视觉模式在同一份 JSON 上追加当前 RGB 帧。两者保留上三轮文字与动作，统一使用本卷严格的 `x y action_type` 语法。原编码模式仍只看 RGB。动作生效、战争迷雾、自动等待和生命值计分都交给同一游戏与验分器。

在仓库根目录预览，无需调用模型。正式作答沿用下方的独立验分和整卷重复次数。不同作答模式分开汇总。

```bash
for profile in codex-deepseek game-llm game-vlm; do
  harbor run --game-suite towermind-exam --standard -l 1 \
    -c "configs/harbor/$profile.json" --show-instruction
done
```

[同题运行命令与比较边界](../../../docs/direct_play.md) · [固定控制器接口](direct_player.py)

## Harbor 0.31.0 接入

本卷 v1.4.1 的 25 个任务声明 `coding`、`direct_llm`、`direct_vlm`。程序读取 512×512 RGB，提交两个坐标和动作类型。第 4、5 关各 3,600 秒，第 6–8 关各 2,400 秒。无额外固定步数。直接视觉模式由固定控制器提交模型动作。

使用受限网络。正式汇总校验准备副本和冻结源卷的摘要，按本卷规则计分。历史作业与本版分开统计。

```bash
harbor run --game-suite towermind-exam --standard --for-agent-type coding --list
harbor run --game-suite towermind-exam --standard -l 1 -a codex --show-instruction
```

以下回归检查不调用模型。

    python game_first_exam/tests/test_exam_binding.py
    python game_first_exam/benchmarks/towermind/test_exam.py

### 收卷与独立验分

模拟器完成收卷后，用 episode_evidence.py 对 episode.jsonl 和 final.json 计算 SHA-256。独立验分器先核对这两份文件、冻结实例、请求编号、动作步序、累计奖励和自动结算边界，再按本游戏的规则计分。缺失或不一致的证据按基础设施错误处理。摘要用于检查可信模拟器交付过程中的完整性，无法认证被整体替换的模拟器。录像用于复查，编码失败不影响原生得分。

### 本版固定输入复测（v1.4.1）

基于 `main@a95d802a`，`python ci_checks/check-games.py` 通过。下表列出 Harbor 0.31.0 在受限网络下的样例。每局启用了资源限制，核对了监控、独立验分和录像帧数。直接作答使用固定回复代替模型请求。本轮未调用模型，样例分数仅用于复核。

| 入口 | 任务 | 步数 | 主分 | 监控样本 | 录像帧数 |
|---|---|---:|---:|---:|---:|
| `coding` | `towermind-level-4-i01-standard` | 116 | 0 | 8 | 117 |
| `direct_llm` | `towermind-level-4-i01-standard` | 116 | 0 | 4 | 117 |
| `direct_vlm` | `towermind-level-4-i01-standard` | 116 | 0 | 4 | 117 |

直接作答的文本和图文样例使用相同输入序列，分别核对了玩家 JSON 和带图像的观察。结束控制后仍按原规则等待终局。

### 历史版本的固定输入复核（v1.3.3）

基于 `main@a95d802a`，`python ci_checks/check-games.py` 与 Harbor 0.31.0 的 `coding` 入口检查均通过。用固定动作或程序运行 25/25 题，未调用模型 Agent。已完成的试次均核对了资源监控记录、独立验分和录像。

连续提交 3 次 `0 0 6`，再自动结算 113 步。按冻结种子重新打开原生 Unity 环境，核对图像、文本、奖励和判终。

| 任务 | 种子 | 过程 | 判分字段与结果 | 录像 |
|---|---:|---|---|---|
| `towermind-level-4-i01-standard` | 101 | 116 步，原生终局 | `exam_score` = 0 | 实录 117 帧 |

本地有 1 题出现监控采样时间戳回拨，按记录顺序核对了样本数和容器配额。
