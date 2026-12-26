# Mini Metro v1.3.0 第一阶段自检

本次测试对应 [PR #64](https://github.com/NJUAgent/Game_exam/pull/64) 的实现 [79182ca9](https://github.com/NJUAgent/Game_exam/commit/79182ca935e69682c5a71a8de031190ca27172e4)，分支已同步 `main` 的 `a95d802a`。覆盖四图各十个固定种子。Harbor 对照使用内置控制器，未调用真实模型，未生成正式 Agent 排名。[复跑命令](README.md#复跑)和[完整原生回归](README.md#原生回归)可在仓库根目录运行。

## 注册、入口与题面

[注册表](../../../configs/game_benchmarks.toml) 中的 `label` 为 Mini Metro，`schema` 指向 [instance_schema.py](../../benchmarks/minimetro/instance_schema.py)，`contract` 复用 [client_exam.py](../../../scripts/benchmark_tools/client_exam.py)。标准模式使用会话截止规则。请求、去重、服务计时、网络准备、采集和报告均复用公共接口。游戏专有逻辑限于玩家环境适配、实例约束、可信计数器校验和固定面板排名。

40 题均只声明 `coding`。程序通过 GameClient 读取含鼠标指针的 192×108 RGB PNG，提交文本 `k x y`。八种事件使用 0–7，坐标范围为 0–191 和 0–107。客户端没有结构化地图、分数或逐步奖励。当前 [Agent 契约](../../../configs/game_agents.toml) 中，`direct_llm` 需要无图输入，`direct_vlm` 需要 `native-rgb-v1`，两者均要求枚举动作。两种 CUA 入口要求随墙钟推进的画布。此处为 `player-fast-rgb-v1`，只按请求推进。四种不兼容入口均在预览阶段被拒绝。

- 对 Codex 和 Claude Code 两份配置逐题生成受限副本，80/80 次选中各题的 `instruction.md`。检查实发题面哈希、网络说明、原题和运行副本摘要。原题使用公共网络模板，正式排名要求 `restricted`。
- 核对[题面](minimetro-delta-i05-standard/instruction.md)和[共享手册](../../benchmarks/minimetro/public/PLAYER_MANUAL.md)。只能进行一局，36,000 次决策上限，原生结束优先。两名乘客同时处于站内连续等待至少 40 个模拟秒的状态时结束。
- 会话墙钟共 600 秒，含思考和工具调用。首次观察或首个合法动作启动服务计时。`spec()` 不启动服务计时。观察及相同请求重试不耗步。暂停消耗决策和墙钟。

## 上游与逐步核对

直接运行 [python_mini_metro 的 PlayerPixelEnv](https://github.com/yanfengliu/python_mini_metro/tree/09ff4df952f41fffafee60363fab9d6e8ca9c6a5)，核对 [SOURCE.json](../../benchmarks/minimetro/SOURCE.json) 中的提交和源码树。随附的 82 个文件含 MIT 许可，逐字节一致。打包保留玩家运行所需文件，排除训练、演示和特权环境。上游使用 Python 3.13.5，套件使用 Python 3.12.10。将原生像素由 CHW 转成 PNG 传输，未改动引擎规则、速度、渲染或奖励。测试固定种子与动作序列，录像播放帧率不参与游戏计时。

同一输入分别送入原生环境和适配器。比较初始像素及每步的动作、像素、奖励、终止与截断标记、模拟毫秒、送达数。[逐局轨迹摘要](../../tests/benchmarks/minimetro/native.json) 40/40 一致，全部原生结束，共 43,179 步、764 人。Classic、River、Delta、Lake 平均送达依次为 18.9、19.0、19.2、19.3。四图均分 19.1 仅用于引擎回归。参考动作由上游示范程序离线生成，正式选手无法从主容器读取它们。

另在四图各启一次 HTTP 服务，通过公开客户端执行参考动作。逐步核对响应和终局，解码录像并核对初始帧及每个动作对应的帧数。

| 地图 | 种子 | 决策数 | 模拟毫秒 | 送达 | 录像帧数 |
|---|---:|---:|---:|---:|---:|
| Classic | 0 | 958 | 95,784 | 20 | 959 |
| River | 0 | 1,039 | 103,884 | 19 | 1,040 |
| Delta | 4 | 1,148 | 114,750 | 22 | 1,149 |
| Lake | 0 | 1,000 | 99,967 | 20 | 1,001 |

## Harbor 最小运行记录

Harbor 0.31.0、Docker 29.1.3、Compose 2.39.4。使用独立的离线 Docker 测试守护进程，外层 Docker-in-Docker 容器以 privileged 模式运行。该权限仅用于托管测试守护进程，未授予选手容器。以 `RCB_LIMITS_ENFORCE=1`、`--game-network restricted`、`--game-agent-type coding` 和 `game_harbor:GameRecords` 运行 [Delta i05](minimetro-delta-i05-standard)，种子 4。启动期间有网络探针超时，开局前失败的作业不计分。使用新作业名重跑，保留原网络策略。

| 控制器 | 决策 | 送达 | 模拟毫秒 | 终局 | 录像帧 | 监控样本 / 含主容器 |
|---|---:|---:|---:|---|---:|---:|
| oracle | 1,148 | 22 | 114,750 | `native_terminated` | 1,149 | 7 / 5 |
| nop | 0 | 0 | 0 | `agent_finished` | 1 | 3 / 2 |

正对照 `7R8dJBP` 和零操作对照 `f8MC9DD` 均通过 [Harbor 对照检查器](../../../ci_checks/check-minimetro.py)。两份 GameRecords 报告完整，均为独立验分、资源限制启用、监控无缺测、无超限。使用验分镜像内的评分及资源检查代码在独立进程重算，两局的 `reward.json` 和 `resource_limits.json` 均与 Harbor 产物相同。两个控制器的运行副本 DIGEST 前缀分别为 `2f45a856` 和 `505715c2`。

内置 nop 立即返回。为降低快速机器上主容器漏采的风险，CI 仅为 nop 附加[测试钩子](../../../ci_checks/nop_sampling.py)，在控制器返回后、收集前等待 10 秒，留出两个监控采样周期。该钩子不读取监控数据，不调用游戏，不改变正式任务。

额外的采样测试 `9cNT5ba` 启动时 Docker 阻塞，监控器 120 秒内未发现主容器。即使后来采到数据，GameRecords 仍给出 `resource_monitor_missing=1`、`valid=false`、`infrastructure` 和 `score_incomplete`。该作业排除在有效对照之外。

另用同样的 CI 采样设置启动 `z9LXXdq`，已封存 6 个监控样本，其中 5 个含主容器。复核动作、录像、终局和资源记录，结果与普通 nop 相同。此处只将上表两份完整报告作为最小验收记录。

请求 ID 唯一，逐步奖励之和等于原生回报，轨迹末项与封存终局一致。解码全片后帧数等于决策数加一。Delta 正对照与独立 HTTP 对照的 1,148 个动作、奖励、状态哈希、录像和末帧均一致。对轨迹和录像的 9 份异常副本全部拒绝，覆盖互换不同帧数的 MP4、移除录制元数据、改动终局步数、复用请求 ID、改动增量奖励和改动参考动作。正对照 MP4 的 SHA-256 为 `cfc0bda1b8d82d2d9a10db3e04cf9580047a102b56d173634d06f88867be62f9`。

- 原题 DIGEST 为 `sha256:6303d81a3b8897bec5e7c6697d9fb6eee24bdee6ad1c10ea122b5d4c3e8d3cbf`。实发题面 SHA-256 为 `731bd39c858f4d56bc03f510ecef9192af6a4fc3b9741fd4e027ee59d955f3a3`。启动器按 Agent 身份生成受限副本，复核时分别重建对应的 DIGEST。
- 网络记录显示，主容器启动时断网，操作阶段仅放行 `sim`，收集前恢复断网。监控器无网络。对照实测日志和 Harbor 的分阶段收集逻辑，先停止主容器，再依次封存监控、模拟器数据。验分使用独立镜像和隔离网络，策略全程为 `no-network`。另逐层核对镜像。主镜像的任务文件只有公开客户端、连接模块和玩家手册。原生代码及实例在模拟器，验分器使用单独的实例和评分代码。
- 监控采样确认主容器为 1 CPU、1 GiB、256 个进程或线程，模拟器为 1 CPU、2 GiB、128 个进程或线程。主容器的 2 GiB 写入额度由监控器执行。监控器自身配置为 0.5 CPU、256 MiB、64 个进程或线程，使用受信任的 PID 和 cgroup 视图。
- 另在服务层对 40 个实例逐一执行零操作退出。全部得到 `agent_finished`、0 步、0 分、0 模拟毫秒和 1 帧录像。此项没有经过 Harbor 调度。

## 验分、榜单与回归

[验分规则](../../benchmarks/minimetro/metric_rules.py) 复核原生送达总数及其与回报和成功标记的关系。每次送达加一，消费线路余额不扣分。成功标记仅表示有送达。每图取十局均值，四图等权。保留原生分，未做跨套件百分制归一化。[排名工具](../../../scripts/rank_minimetro.py) 在总榜和分图榜使用并列跳位排名。六项排名回归含完整模拟面板、缺卷、重复、改分、改题、计时预算、重试和并列情形。单题对照没有资格出榜。

- 复验 F01。原生 60 Hz 时钟每次决策最多推进 6 个整数 tick，依次为 17、17、16、17、17、16 毫秒。按暂停、1×、2×、4× 和原生终局的末步前缀校验。40 份既有封存记录与本次回放步数、时钟、分数一致，全部通过。仅把时钟改成 `400 × 步数 − 1` 的 40 份副本全部拒绝。仅将送达加一的 40 份副本也全部拒绝。Classic 种子 0 的 95,784 毫秒通过，383,199 毫秒被拒。
- 重新生成 40 份任务 DIGEST，刷新 main、sim 和 verifier 的镜像引用。核对 `game-files 0.7.3`、`connection-files 0.1.0`、`minimetro-files 0.1.1`、`minimetro-manual-files 0.2.0` 和 `monitor 0.5.0` 的固定摘要。构建使用本地固定内容，未发布镜像。
- `python ci_checks/check-games.py` 通过全仓 84/84 题。公共测试 123 项（含上述 6 项排名测试）、Harbor 57 项、配置、选题、题面和其他入口回归 112 项、`MINIMETRO_FULL=1` 原生测试 7 项，共 299 项通过。实际模型的工具轨迹、调用身份及联网行为留待后续实测。
