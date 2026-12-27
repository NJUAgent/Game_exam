# CodinGame 2.0.0 第一阶段自检

本轮对齐主仓 `a95d802` 和 Harbor 0.31.0。三套试卷处于开发阶段。未调用真实模型，未评估模型工具轨迹或作弊情况。

## 入口与边界

16 份任务均声明 `coding`。每个席位有 600 秒读题、编写程序、使用公开场景练习和保存 `/app/output/bot.py`。作者不能逐帧操作游戏。练习和正式赛均由常驻策略进程读取本席文本输入并在原生时限内输出动作。没有单步语言模型、视觉模型、桌面或交互式回放入口。三份离线手册分别随 Selenia City、LOCM 和 Code à la Mode 提供。

- 使用公共 `game-submission/1.0`、任务生成规范、独立验分、监控与 GameRecords。专用练习服务负责把原生标准流转给作者侧程序并保存可信回放。正式赛需要等待多个独立作者提交、校验凭据和轮换座位，由外部竞技场统一运行。
- 源任务采用项目统一白名单。通过项目默认 restricted 入口发起试次时，公共暂存步骤将标准白名单收紧到练习服务。模型推理路由由主仓管理。本轮 oracle 和 nop 不需要模型出网。作者、sim 之间没有共享提交卷。设置和独立验分阶段禁网。
- 作者容器 2 CPU、1.5 GiB、128 PID、2 GiB 写入额度，模拟器 2 CPU、1 GiB、128 PID。实测试次先收集作者输出并停止作者容器，再由监控和 sim 依次封存采样与练习收据。验分器检查源码、摘要、练习原生分及回放帧数。竞技场按题目和席位核对快照、裁判版本和独立验分，要求发布赛有有效采样，且停止后的封存时间仍在预算内。靠近截止时间时，采集开销可能导致拒绝入赛。
- Harbor 的 0 或 1 分仅表示是否完成练习和有效交付。正式赛按[三卷规则](TRACKS.zh.md)独立计分。单卷缺题不出总分。单人、双人、三人分开排行，双人换边，三人全排列。胜负积分为主，分差榜需要预注册校准。

## 原生对照

核对 [15 个仓库及提交](exams.json) 与服务器检出版本，并按原生包清单核验文件。每款取一组无超时的公开练习对照，均用相同输入和座次。14 款由另一 Java 入口直接调用对应版本的 SoloGameRunner 或 MultiplayerGameRunner，记录双方各席读到的输入行和输出，按顺序比对。Mean Max 将同一动作流直接送入旧版 Referee 比对各次调度。原生包与 SDK 共用，未用第二套独立编译的裁判。

| 游戏 | 观测与动作 | 本组原生分，按座次 | 帧数 | 内容有差异的帧 |
|---|---|---|---:|---:|
| Ants，单人和双人共用裁判 | 地图、资源与蚁群，布置信标 | 6 / 27 | 43 | 0 |
| Selenia City | 月度地图与预算，建造运输网络 | 1，通关标记 | 401 | 0 |
| Seabed Security | 无人机、扫描和雷达，每机一行指令 | 47 / 9 | 165 | 0 |
| Olymbits | 四项赛事状态，共用一次方向选择 | 5832 / 0 / 3564 | 301 | 0 |
| SnakeByte | 棋盘、蛇身与食物，按蛇给方向 | 21 / 21 | 401 | 0 |
| Legends of Code & Magic | 选牌和对战状态，选牌或出牌攻击 | 1 / 0 | 105 | 70 |
| Bender Episode 4 | 迷宫，一次输出完整程序 | 1，通关标记 | 17 | 6 |
| Mad Knights | 棋盘与合法落点，选择跳跃目标 | 1 / 0 / 2 | 54 | 51 |
| Poker | 筹码、可见牌与合法下注，选择动作 | 2110 / 2690 / −3 | 916 | 916 |
| BlockOut | 方块朝向和空间，选择落点 | 1 | 245 | 0 |
| Minesweeper | 可见棋盘，提交坐标 | 0 | 3 | 3 |
| Potion Brewing | 配方、法术和库存，调制或施法等 | 18 / 18 | 201 | 0 |
| Ocean of Code | 潜艇信息与行动历史，提交组合指令 | 2 / 3 | 602 | 362 |
| Code à la Mode | 厨房、订单和伙伴状态，移动或使用设备 | 0 / 0 / 0 | 607 | 607 |
| Mean Max | 单位和物理状态，三辆车各一条指令 | 22 / 20 / 43 | 200 | 0 |

逐席输入、玩家输出、原生结果、可用计分元数据和终局帧数相符。4,261 帧中有 2,015 帧原始绘制记录不同，抽查看到绘图命令顺序不同。Poker 裁判日志另含时间戳，Seabed 摘要中集合顺序有差异。未证明逐帧视觉等价或不可见状态完全一致。练习保留原生 JSON，正式赛可导出 SDK viewer，Mean Max 保留原生帧。

Minesweeper 固定随机种子并沿用首击安全重采样，Potion Brewing 显式指定 Java 泛型，Mean Max 使用固定摘要的兼容层连接旧协议、注入种子、导出帧和结果并处理超时。LOCM 使用旧 SDK 的联赛属性。详见 [扩展构建](extend_native.py) 和 [SDK 入口](Match.java)。本机负载下出现过原生超时，四款对照在双方 JVM 同时指定 `-XX:TieredStopAtLevel=1 -XX:ActiveProcessorCount=2` 后取得，涉及 Seabed、Olymbits、SnakeByte 和 Poker。没有放宽任何原生时限。这些诊断结果不能用于估计正式赛超时率。

## 自检与复现

- `python ci_checks/check-games.py` 通过全部 60 份冻结任务。三个 `harbor run --game-suite codingame-{one,two,three} --standard --list` 入口分别列出 5、6、5 题。
- `bash game_first_exam/tests/run.sh common` 在 Python 3.12 环境通过 116 项。`python game_first_exam/tests/test_game_harbor.py` 通过 57 项。`python -m unittest discover -s game_first_exam/benchmarks/codingame` 通过 23 项，包括双端口握手和双向首行传输、错误端点及响应拒绝、练习回放冲突、无练习、无效程序、封存超时和策略替换。
- 对留存的三卷共 340 局评分夹具调用本版汇总器。73 组检查包含 3 组完整对照、3 组缺题无总分和 67 组错误记录拒绝输出。覆盖单字段冲突、缺局、重复、换座、替换回放或策略等情况。没有把这些历史夹具当成本版 Harbor 正式赛。

## 宿主机练习对照

此前将练习客户端和原生裁判通过宿主机回环接口连接，使用生成的参考程序逐款运行，核对练习收据、原生回放和交付校验。该测试将容器地址和路径映射到本机测试目录。Mean Max 和 Code à la Mode 在小包传输时反复超时，练习连接两端启用 TCP_NODELAY 后复测。默认 JVM 参数和限制即时编译的诊断参数各跑一轮，每轮 15 局，无原生超时。两轮各席动作、终局分数和帧数均与上表对照相符。Minesweeper 的参考策略原生失败，仍完成有效练习。另对 15 款裁判各提交一组无效或不完整的指令，均取得原生终局，包含无效动作、未及时提供足够行数和出局。未穷举终局后多余输出。

## Harbor 0.31.0 容器复测

2026-12-27 在 4090 上复测。此前高负载时，Harbor 的网络能力探测超过 30 秒而失败。本轮启动前，系统 Docker 的同一探测在 0.778 秒返回支持。随后用旧版客户端复现了另一处故障。它直接发送 `start`，透明代理只能识别目标 IP，无法匹配白名单里的 `sim`。作者没有完成练习，验分器给出 0 分。

`codingame-files-1.0.3` 让控制和玩家连接分别向 `sim:8787` 和 `sim:8788` 发送 HTTP Upgrade 请求。服务核对路径、主机和协议，客户端确认 101 响应后才启动原生数据流。复测日志显示两个端口均按 `sim` 转发。保留 Harbor 的网络策略、600 秒预算、原生回合时限和评分逻辑。

### 复现

按[运行说明](README.md)准备全部练习引擎。使用仓库的单并发、无重试配置，每题运行一次独立参考策略。双人和三人任务各验证一个独立作者席位。负对照和 Selenia City 单题正对照采用默认资源监控配置，三套卷另启用资源超限强制执行。

```bash
for agent in oracle nop; do
  harbor run --game-suite codingame-one --standard --family selenia --game-network restricted \
    -c "configs/harbor/$agent.json" --plugin game_harbor:GameRecords \
    --jobs-dir "$JOBS" --job-name "selenia-$agent" -y
done
for track in one two three; do
  RCB_LIMITS_ENFORCE=1 harbor run --game-suite "codingame-$track" --standard --game-network restricted \
    -c configs/harbor/oracle.json --plugin game_harbor:GameRecords \
    --jobs-dir "$JOBS" --job-name "$track-oracle" -y
done
```

4090 的系统 Docker 使用经典镜像存储，无法按本地未发布的仓库摘要解析文件镜像。本机辅助程序在构建阶段核对三个文件镜像的 OCI manifest 摘要和本地镜像配置 ID，仅在临时 Dockerfile 中改用已核对的本地标签。仓库仍固定摘要。没有修改 Harbor 或 Docker 守护进程配置，未发布镜像，未验证从远端拉取新镜像。

### 验证记录

| 运行 | 有效试次 | 有效交付 | 练习回放帧数 | 资源采样数 | 最长封存用时 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Selenia City 正对照 | 1/1 | 1 | 401 | 4 | 15.107 秒 |
| Selenia City 空提交 | 1/1 | 0 | 0 | 3 | 无可用策略 |
| `codingame-one` | 5/5 | 5 | 709 | 15 | 10.334 秒 |
| `codingame-two` | 6/6 | 6 | 1,517 | 19 | 14.786 秒 |
| `codingame-three` | 5/5 | 5 | 2,078 | 19 | 15.233 秒 |

Selenia City 正对照在公开 test1 获得 27,400 点，原生通关标记为 1，练习回放 SHA-256 为 `d6506eee8a92424f4a76c45f752f36fae4c5dbde3ab0bab7335a49c4d8d60497`。空提交无练习收据，独立验分器记录 `missing submission: bot.py`。三卷中 Minesweeper 的练习原生分为 0，策略仍完成有效交付。

- 各作业的 `game-report/summary.json` 均为 `complete`。试次记录显示，作者网络策略依次为禁网、仅允许 `sim`、禁网。验分器使用独立容器、独立网桥并全程禁网。监控采样已封存，无资源越限或缺失记录。
- 逐试次对照 `result.json`、`verifier/final.json`、`verifier/resource_limits.json`、冻结的 `bot.py` 和 `artifacts/data/` 下的原生回放与收据。三卷 16 份策略均通过竞技场的 `practice_provenance(..., require_cutoff=True)`。封存用时从作者开始算到 sim 封存，包含停止和采集开销。
- 三卷共 4,304 帧，含两次不同配置的 Ants。未发现原生超时。与此前宿主机默认 JVM 练习逐项比较，玩家输出、原生分和帧数均一致。1,876 帧的原始绘制记录不同。抽查 Bender 可见实体更新和子节点顺序差异，未验证像素级等价。Poker 的 916 条裁判输出中有 1 条不同，包含日志时间戳、Java 对象标识等差异。三席玩家输出均一致。

本轮覆盖练习、交付、独立验分和竞技场入场校验。没有调用真实模型，也没有重跑正式赛或生成新的排名。
