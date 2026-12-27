# Opus Magnum

[opus-magnum-exam v4.2.4](../../../configs/game_suites/opus-magnum-exam.toml) 使用 4 份固定的原生 `.puzzle` 题面。模型通过标准客户端读取题面并提交二进制 `.solution` 文件的 Base64 编码。每题用同一实例独立运行 3 次，种子为 0，共 12 局。

## 通关条件

一台机器在同一次模拟中交付每种产物至少 6 份。四份题目的 `output_scale` 均为 1。固定版 [omsim](https://github.com/ianh/omsim/tree/7f2f44786915b75381c6ddb5e2b75c8775cb678e) 按产量最少的输出判定通关。考试另要求每个原料及产物编号只放一个对应端口，所有输出均为 `out-std`。原生指标 `overlap`、`duplicate reagents` 和 `duplicate products` 都必须为 0。

每局限时 1,800 秒，最多提交 12 次，无法重置。单次解文件最多 3,072 字节，编码后最长 4,096 个字符。布局不合规会消耗一次提交。首个合规解通过即结束。有效作答的单局主分为 `completion_score`，通关得 100 分，未通关得 0 分。`solved`、Harbor 的 `success` 和原生回报仍用 0 或 1 表示。成本、周期、面积和指令数只作诊断。

| 统计档位 | 题目 | 目标 | 计分组 |
|---|---|---|---|
| O1 | Elbow | 将两种原料拼成一条带折角的分子链 | 单输出 |
| O2 | Conversion | 用钙化工序转化元素并制造两种产物 | 多输出 |
| O3 | Triage、Weave | 三路分拣和三种分子同步生产 | 多输出 |

## 本地调试与终止规则

作答容器预装 GCC、C 标准库头文件、Make 和与判题器同一提交的 `omsim` 命令行程序。模型可以把客户端返回的题面解码保存为 `input.puzzle`，用 `omsim --puzzle-file input.puzzle -- candidate.solution` 自测。还需核对端口和重叠。本地调试消耗作答时间，只有通过客户端正式提交的解才进入终局。作答容器不含正式题面文件、参考解或判题适配器。

本卷使用 `output_limit_policy = "grade_final"`。作答超时或单次生成达到输出上限时，评分脚本核验已封存的终局和验证器结果。已通关保留 100 分，未通关记 0 分，均占一次有效作答。识别输出截断要求任务摘要匹配、Codex 非零退出，且 Harbor 异常与 Codex 日志中的末条事件都指明 `turn.failed` 和 `max_output_tokens`。仅有退出码、工具打印的字符串或已恢复的错误均不足以认定截断。

单次生成截断与整局 token 超支分开处理。若网关判定整局超出 token 预算，且奖励记录没有 `ended_session_end` 字段，该局按预算规则计 0 分。正式对比应固定模型配置并报告截断次数。

- **作答时限**　Harbor 限制每局作答 1,800 秒。模拟器从首次观测或首次接受动作时开始单独计时，读取 `spec` 不启动该计时。模拟器按单调时钟检查新提交，达到 1,800 秒时关闭本局。截止前已受理的提交仍可完成判定，以封存结果为准。客户端的剩余秒数不会延长 Harbor 时限。
- **提交上限**　第 12 次提交仍可通关。单次模拟与布局校验共用 60 秒，超时会消耗本次提交。剩余时间和次数都充足时才可重试。
- **资源监控**　原项目 `0.5.0` 监控器从环境启动开始计时，按系统时间更新 `usage.json`。系统校时可能让 `time_left_s` 跳变。该值只供参考，请保留原始监控记录。
- **收卷窗口**　Harbor 结束作答后，模拟器先完成已受理的判定，再封存终局和录像。收卷命令每秒检查一次，最多等待 90 秒，为最长 60 秒的判定和封存留出时间。检测到 `collection.ready` 后立即核对 `final.json`，命令本身的超时上限为 120 秒。收卷不增加作答时间或提交次数。若收卷出现警告，请核对 `artifacts/data/final.json` 和验证器记录，缺失终局时不能直接按未通关计分。

## 准备与运行

按[仓库说明](../../../README.md)安装 Harbor 0.31.0 和 Docker Buildx。在 Linux 环境的仓库根目录列出任务，然后准备本地引擎和题面镜像。

```bash
harbor run --game-suite opus-magnum-exam --standard --list
docker build --platform linux/amd64 -t game-exam-omsim:7f2f447 game_first_exam/benchmarks/opus_magnum
python game_first_exam/benchmarks/opus_magnum/build_assets.py
```

题面保存在 [puzzles/](puzzles/)。构建和运行时都会核对标识与摘要。模拟器使用 omsim 的默认仿真限制。引擎在导管复制和部分轨道重置上的已知差异见上游 README 与 COPYING。录像展示提交和判定面板。

按 [Harbor 配置说明](../../../configs/harbor/README.md) 配置凭据后，下面的示例会调用付费模型。每轮使用独立作业名，保持模型和配置相同。

```bash
for round in 1 2 3; do
  harbor run --game-suite opus-magnum-exam --standard \
    -c configs/harbor/codex-deepseek.json --plugin game_harbor:GameRecords \
    --job-name "opus-magnum-r${round}"
done
```

## 正式评分

- **整卷成绩**　4 题各 3 局，共 12 局。单输出组占 25%，多输出组占 75%，等价于 `100 × 通关局数 ÷ 12`。每题占 25%，O1、O2、O3 只用于分析。
- **公共报告**　`completion_score` 为单局的 0 或 100 分。公共报告的宏平均对两个任务组等权，且可能将截断后未通关的局标为 `not_a_result`。决定是否补跑前，先查本卷的 `output_limits` 和 `voids`。

在仓库根目录运行[评分脚本](score_exam.py)，传入同一配置、同一试卷版本的原始作业目录。当 `complete` 为 `true` 时，读取顶层的 `score_100`，结果保留一位小数。`null` 表示尚无正式成绩。

```bash
python game_first_exam/benchmarks/opus_magnum/score_exam.py \
  jobs/opus-magnum-r1 jobs/opus-magnum-r2 jobs/opus-magnum-r3
```

- `puzzles`、`levels` 和 `families` 分别报告每题、三个档位和两个计分组的 `wins`、`graded`、`success_rate`。分母只包含已判分的有效作答。零局时成功率为 `null`。档位用于分析难度，不参与加权。
- `output_limits` 记录已计分的截断局及其通关状态。即使公共报告标为无效，也不能补跑已计分的局。
- 每个作业内每题最多一局。脚本检查任务摘要、模型、作业锁和单局标识，复核封存的 `final.json`、验证器结果和 Harbor 记录。不同版本、重复结果或相互矛盾的记录会报错。`unresolved` 表示证据待核查，不能直接补跑。
- 只补跑 `voids` 中已确认因基础设施故障作废的局。保留原作业和锁文件，记录原因，用原配置和 `-i '任务全名'` 单独运行受影响的题，再把新作业目录追加到评分命令。第四次有效作答会被拒绝。

## Harbor 0.31.0 接入

本卷 v4.2.4 的 4 个任务声明 `coding`。需编程生成解文件并编码为 Base64，最多 3,072 字节、4,096 字符、12 次尝试、1,800 秒。

使用受限网络。正式汇总校验准备副本和冻结源卷的摘要，按本卷规则计分。历史作业与本版分开统计。

```bash
harbor run --game-suite opus-magnum-exam --standard --for-agent-type coding --list
harbor run --game-suite opus-magnum-exam --standard -l 1 -a codex --show-instruction
```

以下回归检查不调用模型。

    python game_first_exam/tests/test_exam_binding.py
    python game_first_exam/benchmarks/opus_magnum/test_exam.py

### 收卷与独立验分

模拟器完成收卷后，用 episode_evidence.py 对 episode.jsonl 和 final.json 计算 SHA-256。独立验分器先核对这两份文件、冻结实例、请求编号、动作步序、累计奖励和自动结算边界，再按本游戏的规则计分。缺失或不一致的证据按基础设施错误处理。摘要用于检查可信模拟器交付过程中的完整性，无法认证被整体替换的模拟器。录像用于复查，编码失败不影响原生得分。

### 固定输入复核（v4.2.4）

基于 `main@a95d802a`，`python ci_checks/check-games.py` 与 Harbor 0.31.0 的 `coding` 入口检查均通过。用固定动作或程序运行 4/4 题，未调用模型 Agent。已完成的试次均核对了资源监控记录、独立验分和录像。

用无效二进制及长度边界测试前 11 次提交，最后一次提交 Conversion 解法。另用原生 omsim 逐份核对错误、成本、周期、指令数和面积。

| 任务 | 种子 | 过程 | 判分字段与结果 | 录像 |
|---|---:|---|---|---|
| `opus-magnum-multi-output-i02-standard` | 0 | 12 步，原生终局 | `completion_score` = 100 | 实录 13 帧 |

本地有 1 题出现监控采样时间戳回拨，按记录顺序核对了样本数和容器配额。
