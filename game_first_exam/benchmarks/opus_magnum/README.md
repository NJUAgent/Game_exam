# Opus Magnum

[opus-magnum-exam v4.2.0](../../../configs/game_suites/opus-magnum-exam.toml) 使用 4 份固定的原生 `.puzzle` 题面。模型通过标准客户端读取题面并提交二进制 `.solution` 文件的 Base64 编码。每题用同一实例独立运行 3 次，种子为 0，共 12 局。

## 通关条件

一台机器在同一次模拟中交付每种产物至少 6 份。四份题目的 `output_scale` 均为 1。固定版 [omsim](https://github.com/ianh/omsim/tree/7f2f44786915b75381c6ddb5e2b75c8775cb678e) 按产量最少的输出判定通关。考试另要求每个原料及产物编号只放一个对应端口，所有输出均为 `out-std`。原生指标 `overlap`、`duplicate reagents` 和 `duplicate products` 都必须为 0。

每局限时 1,800 秒，最多提交 12 次，无法重置。单次解文件最多 3,072 字节，编码后最长 4,096 个字符。模拟和布局校验共用 60 秒。布局不合规或单次模拟超时会消耗一次提交，仍可在剩余预算内重试。首个合规解通过即结束。有效作答的单局主分为 `completion_score`，通关得 100 分，未通关得 0 分。`solved`、Harbor 的 `success` 和原生回报仍用 0 或 1 表示。成本、周期、面积和指令数只作诊断。

| 统计档位 | 题目 | 目标 | 计分组 |
|---|---|---|---|
| O1 | Elbow | 将两种原料拼成一条带折角的分子链 | 单输出 |
| O2 | Conversion | 用钙化工序转化元素并制造两种产物 | 多输出 |
| O3 | Triage、Weave | 三路分拣和三种分子同步生产 | 多输出 |

## 本地调试与终止规则

作答容器预装 GCC、C 标准库头文件、Make 和与判题器同一提交的 `omsim` 命令行程序。模型可以把客户端返回的题面解码保存为 `input.puzzle`，用 `omsim --puzzle-file input.puzzle -- candidate.solution` 自测。还需核对端口和重叠。本地调试消耗作答时间，只有通过客户端正式提交的解才进入终局。作答容器不含正式题面文件、参考解或判题适配器。

v4.2.0 的四个任务显式使用 `output_limit_policy = "grade_final"`。模型作答超时或单次生成达到输出上限时，使用封存终局。已经通过的解保留 100 分，未通过计 0 分，均占一次有效作答。输出截断的识别要求当前任务摘要、Codex 非零退出，以及 Harbor 异常和 Codex 末条事件都指明 `turn.failed` 和 `max_output_tokens`。工具打印该字符串、已恢复的错误或单独一条退出码都不够。账户、网关和验证器故障仍按基础设施规则处理。各模型的输出限制可能不同，正式对比应固定配置并报告截断次数。

本版采用资源监控镜像 0.5.3。采样时间 `t` 从启动时刻按单调时钟推进，`wall_t` 记录采样时的系统时间。校时不会改变作答倒计时，实际漏采仍按原阈值检查。启动后的第一个采样间隔内，监控器会每隔约 0.2 秒检查一次作答容器是否已启动。发现后立即恢复正常采样周期。未发现容器时仍标记监控记录缺失。旧版任务包与记录保持原版规则，不能与本版合并。

## 准备与运行

按[仓库说明](../../../README.md)安装项目和 Harbor 0.23.0。以下命令在仓库根目录执行。Windows 用户请在支持 Docker 的 WSL2 Linux 文件系统内运行。前两条只做本地检查，构建命令准备监控程序、本地引擎和四份题面的数据镜像。以下本地构建命令需要 Docker Buildx 和 containerd 镜像存储。0.5.3 监控镜像通过 `build-local` 在本地按固定摘要构建，首次构建需能拉取 0.5.0 基础镜像。

```bash
python game_first_exam/tests/test_opus_magnum_exam.py
harbor run --game-suite opus-magnum-exam --standard --list
python images/monitor/rcb_monitor/inject.py build-local
docker build --platform linux/amd64 -t game-exam-omsim:7f2f447 game_first_exam/benchmarks/opus_magnum
python game_first_exam/benchmarks/opus_magnum/build_assets.py
```

如需额外核验本地监控镜像，运行 `python ci_checks/check-monitor.py --tier advisory --docker game_first_exam/tasks/opus-magnum/*`。默认的远端校验需要镜像已在 GHCR 发布。

题面保存在 [puzzles/](puzzles/)。构建和运行时都会核对标识与摘要。模拟器使用 omsim 的默认仿真限制。引擎在导管复制和部分轨道重置上的已知差异见上游 README 与 COPYING。录像展示提交和判定面板。

按 [Harbor 配置说明](../../../configs/harbor/README.md) 配置凭据后，下面的示例会调用付费模型。每轮使用独立作业名，保持模型和配置相同。

```bash
for round in 1 2 3; do
  harbor run --game-suite opus-magnum-exam --standard \
    -c configs/harbor/codex-deepseek.json --plugin game_harbor:GameRecords \
    --job-name "opus-magnum-r${round}"
done
```

## 正式计分

保留各轮 Harbor 原始作业、任务副本和锁文件。将全部作业目录交给[整卷评分脚本](score_exam.py)。单轮也可以查看已测题目的成功率。

```bash
python game_first_exam/benchmarks/opus_magnum/score_exam.py \
  jobs/opus-magnum-r1 jobs/opus-magnum-r2 jobs/opus-magnum-r3
```

**总分 = 25 × 单输出成功率 + 75 × 多输出成功率**。两组分别有 3 局和 9 局，成功率取 0 到 1。四题各占 25 分。12 局齐全后，`score_100` 等于通关局数除以 12 再乘以 100，保留一位小数。通用报告里的任务族等权均值仅作辅助统计。

- `puzzles`、`levels` 和 `families` 分别报告每题、三个档位和两个计分组的 `wins`、`graded`、`success_rate`。分母只包含已判分的有效作答。零局时成功率为 `null`。档位用于分析难度，不参与加权。
- `output_limits` 单列已计分的输出截断局及其通关状态。通用报告将这类未通过的有效局标为 `output_limit`。
- 每个作业内每题最多一局。脚本检查任务摘要、模型、作业锁和局标识，使用对应实例重新校验封存的 `final.json`，再核对验证器和 Harbor 的结果。不同版本、重复结果或互相矛盾的记录会报错。缺少必要证据的局列在 `unresolved`，整卷不出分。
- 模型作答失败和限时结束的有效结果都会计入三次作答。已确认的基础设施故障列在 `voids`，不占有效名额。保留原作业，记录补跑原因，沿用原配置和 `-i '<任务全名>'` 单独运行受影响的题目。将新作业目录追加到评分命令。第四次有效作答会被拒绝。
