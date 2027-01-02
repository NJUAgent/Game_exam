# Factorio

[正式试卷](../../../configs/game_suites/factorio-exam.toml) · [冻结任务](../../tasks/factorio/)

v6.0.0 使用 [FLE v0.4.3](https://github.com/JackHopkins/factorio-learning-environment/tree/6439e18b7870770454cf91eb36b3d1e6412724f4) 和 Factorio 2.0.73。每次作答从独立的 Lab-play 工厂开始。两种入口都通过 `fle_client.game_client()` 向同一个接口提交受限的游戏内 Python 程序。

## 题目与计分

| 难度 | 题目 | 直接原料 | 权重 |
|---|---|---|---|
| 简单 | 钢材 | 铁板 | 20% |
| 中等 | 发动机单元 | 钢材、铁齿轮、管道 | 20% |
| 中等 | 物流科技包 | 传送带、机械臂 | 20% |
| 困难 | 穿甲弹匣 | 普通弹匣、钢材、铜板 | 20% |
| 困难 | 军事科技包 | 穿甲弹匣、手榴弹、石墙 | 20% |

五题均为独立开局，原生场景、种子 0、零重置。每题三次有效作答取均值，五题等权平均，整卷最后保留一位小数。三档权重分别为 20%、40%、40%。旧版峰值试卷的成绩单独保存。

### 两种入口

| 条件 | Coding Agent | Direct LLM |
| --- | --- | --- |
| Harbor | 内置编码 Agent，默认题面 `instruction.md` | `agents.direct.agent:DirectModelAgent` 的 `text` 变体，专用题面 `instructions/direct_llm.md` |
| 观测 | 通过客户端读取库存、科技、实体、回执和工具说明 | 同一公开接口，固定控制器展示状态和最近 8 轮，较长文本保留首尾并注明省略字符数。最近实体列表展示前 80 项并给出总数 |
| 可执行操作 | 本地编写程序，通过客户端提交 FLE 源码 | 一次模型调用只返回一个围栏标注为 `python` 的代码块或单独一行 `FINISH`。控制器不运行模型生成的本地代码 |
| 预算 | 3,600 秒，最多 64 次受理 | 同左，另限 64 次模型决策，每次最多 120 秒和 4,096 个输出 token |
| 结束 | 交卷、到时或步数用尽 | 另可因 `FINISH` 或决策用尽结束 |

- 真实模型和固定控制器从公开的 FLE 工具说明开始。科技可能尚未解锁。游戏内只允许 [REPL 白名单](repl_source.py)规定的工具、属性和语法。变量、赋值、条件、`for` 循环和部分异常处理可用，自定义函数、导入、文件及网络操作不可用。一次提交可含多次 FLE 调用。
- 两者使用同一份 `tests/instance.json`、同样的原始场景和验分器，独立开局。协议为 `game-standard/2.2`，观测为 `lab-play-text`。不声明 VLM 或 CUA 路由。原生截图只用于复核。
- 文本模式下，格式错误、多代码块、截断和白名单拒绝都会消耗本轮模型决策，不占游戏步，也不会触发第二次请求。已受理程序的报错和超时计一步。客户端最多等候 360 秒，等待时限不能延长作答权限。相同源码和相同步号可取回最近一次已确认的回执。

### 交卷条件

- 原生服务健康后启动会话监控，时钟覆盖规划、模型等待、本地工具、原生执行和逐步产量检查。模拟器读取监控器的只读时间样本，按单调时钟倒计时。到时拒绝新动作，已受理程序沿用原生 120 秒执行上限，保留已生效的变化。
- 每次提交后继续执行原生检查。每窗恰好 3,600 游戏刻，即 60 游戏秒。产量严格提高时追加一窗，首次未提高时停止检查。客户端的 `reward` 是该次提交的最高自动产量，`native_goal` 为原生达标标记。达到 16 后仍可继续操作同一工厂。
- 到时、第 64 步或选手主动结束作答时封存工厂，不再接受控制，不占提交次数。原生单步达标、操作结束和试卷满分分别记录。验收、收集和验证器的基础设施超时独立于选手预算。

### 双工厂验收

游戏暂停后，在同一刻保留原厂，并在隔离的地图上按原布局重建空厂。复制地形、剩余矿藏、建筑、朝向、配方、机械臂过滤设置和电线连接。新厂没有角色、背包、库存、带上物品、燃料、在制品、储能或预装蒸汽。两厂共享已解锁科技，分开统计生产。引擎运行 8 个连续游戏分钟，期间禁止选手操作。

| 项目 | 分值 | 计算方式 |
|---|---:|---|
| 峰值 | 10 | 原生历史窗口和原厂最初 5 窗的最高自动产量除以 16，封顶为 1 |
| 原厂 | 20 | 原厂第 1 至 5 窗的持续产量系数 |
| 清仓自动化 | 70 | 空厂前 3 窗仅给接电设备临时启动电力。第 4 至 8 窗自主供电，取持续产量系数和补料系数的较小值 |

对五个测量值 `q`，持续产量系数为 `min(sum(q)/80, sum(min(x,12) for x in q)/60)`。满分要求总量至少 80 且每分钟至少 12 件。每项系数乘对应分值再相加，单局达到 100 分记为成功。

补料系数按 [配方清单](metric_rules.py) 将 80 件成品逐层换算为所需原料和中间产品，计入每次配方实际产出的件数。以清仓后正式五窗内各物品的新增产量除以需求量，取最小比值并封顶为 1。开局物品、手工生产和预热期产量均无法充当正式补料。该比值按空厂汇总，没有逐件追踪物品去向。空厂实际生产目标物是独立的必要条件。有限窗口只验证这段时间的自主产能。

逐步产量、同一步内连续两窗的较低产量、直接原料峰值和原生 Inspect 分数仍会记录。封存的 `factory_test` 含两座工厂的分窗数据，断网验证器和汇总器从同一份证据重算三个分项。

## 运行

先按项目说明安装 Harbor 0.31.0。列表检查和试卷测试无需模型。首次运行前用 Docker BuildKit 构建固定版本的 FLE 基础镜像。已有相同提交的完整基础镜像可直接复用。引擎的计时和采样代码由各题的 engine Dockerfile 从固定摘要的 factorio-files 镜像安装。

```bash
harbor run --game-suite factorio-exam --standard --list
harbor run --game-suite factorio-exam --standard -i factorio-steel-plate-throughput-i01-standard -c configs/harbor/factorio-llm.json --show-instruction
python game_first_exam/tests/test_factorio_exam.py
python game_first_exam/tests/test_direct_factorio.py
python game_first_exam/benchmarks/factorio/engine.py
```

以下命令每种模式各跑三轮，每轮五题。使用[对应的 Harbor 凭据](../../../configs/harbor/README.md)，真实模型会产生费用。请在隔离的 Linux Docker 环境执行，准备可按摘要解析本地镜像的 containerd 镜像存储。默认使用受限网络。两种模式请单独汇总，同一模式内保持模型、工具、网络和任务版本一致。单轮试测可以只跑循环的第一轮。

```bash
export RCB_LIMITS_ENFORCE=1
for mode in codex-deepseek factorio-llm; do
  for i in 1 2 3; do
    harbor run --game-suite factorio-exam --standard \
      -c "configs/harbor/$mode.json" --plugin game_harbor:GameRecords \
      --job-name "fle-$mode-$i"
  done
  python game_first_exam/benchmarks/factorio/score_exam.py \
    "jobs/fle-$mode-1" "jobs/fle-$mode-2" "jobs/fle-$mode-3"
done
```

保留 Harbor 原始 job、准备好的任务副本、单局配置、锁文件、验证器目录与 artifacts。汇总器会复核任务摘要、实际 agent 和模型、预算、开局指纹、源码、窗口、原生达标标记、两厂产量、标准事件日志与各处成绩。仅有每题一局时单列 `sample_100`。缺少有效作答或仍有待核查记录时 `score_100` 为 `null`。不同版本或入口不能混合计分。离线替身的直接入口记录标为 `unverified_model`，不计入正式模型成绩。

经确认的环境故障列入 `voids`，可以用相同配置仅补测缺少的题目。汇总时一并传入原 job 和补测 job。缺失证据会阻止出总分，有冲突的证据、重复记录或第四次有效作答会报错。模型自己的失败、未达产与单步超时仍是有效作答。

## 原生执行与证据

- 主容器仅可通过私网 HTTP 访问模拟器。RCON 和游戏端口只绑定引擎容器内的回环地址。模拟器持有引擎桥接 socket，Harbor 使用私有信号收卷。主容器不能读取私有证据、重置工厂或触发收卷。
- 初始状态核验覆盖物品栏、实体、玩家位置与完整科技树。原生程序执行与结果保存在 `artifacts/evidence/episode.json`。框架另存 `artifacts/data/episode.jsonl` 和 `final.json`。截图由原生渲染器生成，编码异步完成。
- 上游使用墙钟等待估算游戏时间。本版在原生生产统计工具中按第 3,600 个游戏刻取样，保留 FLE 动态产量、窗口循环、单步奖励和达标信号，收卷条件由试卷单独控制。测量超时或窗口长度异常时保留环境故障证据。选手动作执行期间游戏仍会推进，机器负载和操作时机仍可能影响产线状态。
- 在固定 Linux 单线程桥接进程中，同步执行原生 REPL 并按原生时限中止。等待已经发出的 RCON 指令完成，避免超时程序在下一步继续执行。只读的连接故障有界重试，执行结果不确定时停止本局并保存故障，禁止自动重放动作。
- `accepted_s` 和 `completed_s` 记录受理和原生调用完成的时间。`control_elapsed_s` 标记停止控制的时刻，最多 3,600 秒。`final.json` 的 `elapsed_seconds` 还包含交卷后工厂测试。直接模式的模型等待、拒绝记录和停止原因见 `agent/direct.jsonl` 及 ATIF。独立验分器核对源码、窗口、受理时序及封存的公开事件流，汇总器再核对任务、监控、控制器、模型与实际回执。
