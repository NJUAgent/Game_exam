# Mini Metro 评测与复跑

套件 `minimetro` v1.3.0 使用 Harbor 0.31.0 和 Game Exam standard 协议。目标是在有限时间内用程序读取像素、拖拽线路、调配车辆并尽可能多地送达乘客。每个 Agent 与模型组合启动一个作业，每局独立编程和运行。没有跨局传递的控制器。

| 地图 v1 | 地形 | 隧道额度 | 种子 | 离线参考平均送达 |
|---|---|---:|---|---:|
| Classic | 无河流 | 无上限 | 0–9 | 18.9 |
| River | 单河 | 3 | 0–9 | 19.0 |
| Delta | 双河 | 4 | 0–9 | 19.2 |
| Lake | 湖泊 | 3 | 0–9 | 19.3 |

每图的 i01 对应种子 0，i10 对应种子 9。40 局均使用显式种子，便于逐局比较。该选择与上游训练脚本按随机流抽取评估局的流程不同。实例及参考动作随仓库公开，适合固定面板比较。正式发布时应注明公开种子及网络条件，防范按实例记忆答案。评测独立泛化能力时需另设未公布的留出集。

[第一阶段自检与最小运行记录](VALIDATION.md) 包含逐步原生对照、Harbor 隔离、录像、计时和计分验证。

## 入口与隔离

[注册项](../../../configs/game_benchmarks.toml) 将 Mini Metro 绑定到[实例校验](../../benchmarks/minimetro/instance_schema.py)和[通用客户端契约](../../../scripts/benchmark_tools/client_exam.py)。交互、服务计时、请求去重、录像、采集和评分入口沿用框架。游戏侧只负责原生环境的输入转换、像素、终局和计数器校验。未增加专用网络协议或模型网关。

40 题均在 `metadata.agent_instructions.by_type` 中声明 `coding = "instruction.md"`。程序可以分析 PNG，通过公开的 `GameClient` 连续发送带坐标的按键或鼠标事件。Agent 推理期间游戏时钟暂停。当前[其他入口的契约](../../../configs/game_agents.toml)与该任务有以下差异。

| 入口 | 本版适用性 |
|---|---|
| `coding` | 支持。题面包含可执行的 Python 观测示例、手册路径、鼠标坐标系、动作语法和时限。 |
| `direct_llm` | 只提供像素，没有文本棋盘。当前直接文本入口要求无图观测和枚举动作。 |
| `direct_vlm` | 当前入口要求 `native-rgb-v1` 和枚举动作。玩家模式使用 `player-fast-rgb-v1` 与三个整数的文本命令。 |
| `cua`、`cua_viewer` | 两者均要求按墙钟持续推进的画布。此处鼠标按下、移动、松开分别消耗一次决策，游戏按请求推进。 |

正式排名仅接收 `restricted` 作业。仓库原题保留框架的公共网络模板。启动器在独立副本中安装所选题面、改写外网说明和容器网络，原题及运行副本各有摘要。直接检查原题无法确认实发网络说明，可运行下文的预览命令。受限模式的环境与验分器默认断网，主容器去掉 `NET_RAW`，只在操作阶段通过 Harbor 代理放行 `sim`。模型配置还可放行一个获准的模型服务域名。无模型对照不需要该额外权限。

资源监控器独立运行且无网络，借助父级 PID 和 cgroup 视图监测主容器。主容器只读挂载限额目录。Harbor 0.31.0 在本任务的独立验分模式下先结束选手进程、收集主容器产物并停止主容器，再按顺序封存监控记录与模拟器数据，最后由独立禁网的 verifier 读取可信终局。其[游戏校验](../../benchmarks/minimetro/metric_rules.py)检查送达、回报、成功标记、决策上限，以及暂停、倍速和末步提前终止下的时钟可达性。验分器不执行选手程序，也不依据选手自报分数计分。按步重放属于独立的原生回归。

## 共享玩家手册

v1.1.0 为四张地图的 40 个任务增加同一份[英文玩家手册](../../benchmarks/minimetro/public/PLAYER_MANUAL.md)。每份题面保留目标、地图限制、必要的操作规则和客户端示例。Agent 可以在容器里执行 `grep -n '^## ' /app/PLAYER_MANUAL.md` 查看目录，或用 `cat /app/PLAYER_MANUAL.md` 阅读全文，无需联网。

手册第 2 节列出 192×108 输入网格上固定工具栏的点击位置。它们是所有玩家共有的界面控件，地图上的站点、乘客、线路和库存变化仍须从像素判断。规则来自固定版本的 [GAME_RULES.md](https://github.com/yanfengliu/python_mini_metro/blob/09ff4df952f41fffafee60363fab9d6e8ca9c6a5/GAME_RULES.md) 和玩家输入实现。操作说明仅涵盖当前玩家模式支持的功能。

手册由独立的 [minimetro-manual-files](../../images/minimetro-manual-files/FILES.json) 镜像提供。更新时只维护一份正文，随后更新镜像版本、哈希、40 个 main 镜像引用、套件版本和任务 DIGEST。v1.2.0 明确按松开位置触发的操作、终局画面、客户端错误和两种计时起点。原生环境、种子、观测、计分和墙钟均与 v1.0.0 一致。v1.0.0 无手册，v1.1.0 与 v1.2.0 使用不同题面和手册。不同任务摘要的成绩分开报告。

## 原生实现和边界

使用 [python_mini_metro 固定版本](https://github.com/yanfengliu/python_mini_metro/tree/09ff4df952f41fffafee60363fab9d6e8ca9c6a5) 的 PlayerPixelEnv。参见 [来源清单](../../benchmarks/minimetro/SOURCE.json)、[MIT 许可](../../benchmarks/minimetro/native/LICENSE) 和 [逐文件校验值](../../images/minimetro-files/FILES.json)。只复制玩家运行所需的原样 Python 文件。原生对照运行于 Python 3.13.5。任务沿用框架的 Python 3.12.10 基础镜像和相同版本的游戏依赖，另加图像和录像包。不同平台的渲染结果需重新验证。

- sim 每局只初始化一次。玩家看到带光标的 192×108 RGB PNG。鼠标和键盘经 `k x y` 传输。点击、拖拽、暂停和倍速沿用原生规则。每次被接受的新决策先处理输入，再推进至多六个 tick。观察和相同请求 ID 的重试不会推进。具体用法见 [任务说明](minimetro-classic-i01-standard/instruction.md)。
- main 提供公开客户端、玩家手册与通用依赖。原生引擎、实例、审计指纹和隐藏坐标都不经客户端返回。参考输入只供 oracle 使用。正式作业使用上述受限网络。录像按 6 fps 播放，不能从视频时长推算模拟时间。
- 全网同时有两名乘客各自在站内连续等候至少 40 个模拟秒时触发原生结束。换乘后重新计时。36,000 次决策截断，同步触发时优先原生结束。每局 Agent 会话墙钟 600 秒，包括读题、工具和等待时间。首次观察或首个合法动作启动服务计时，单独调用 `spec()` 不启动该计时。客户端剩余时间同时受会话截止时间约束。暂停仍消耗决策和墙钟。main 为 1 CPU、1 GiB、256 个进程或线程及 2 GiB 写入额度，sim 为 1 CPU、2 GiB、128 个进程或线程。

## 计分和排名

每局按累计送达人数 deliveries 计分，购买线路只消费余额。保留原生分，未做跨套件的 0–100 归一化。每图取十局算术平均，总分取四图等权平均，等价于总送达量除以 40。总榜及各地图榜均降序，同分并列，下一名按人数顺延。success 表示至少送达一人，仅作诊断。

保留原生结束、达到上限、Agent 提前退出、墙钟耗尽的局数。后两者按封存时送达数计入预算内成绩。达到上限也保留已观察成绩。缺局、基础设施故障、重复任务、摘要变化或证据冲突均阻止出榜。脚本调用公共 GameRecords 重建报告，要求计分和审计证据均完整，再用仓库原题按实际 coding 路由重建受限副本，核对两层摘要与封存评分。附加指令、自定义题面模板、续跑和改动时限的作业不进入固定面板。按 Agent 和模型名去重。评测组织者应统一模型预算、网络、硬件和并发条件，保存原始任务副本、作业目录与对应代码版本。

## 复跑

在仓库根目录按[安装说明](../../../README.md)安装项目及 Harbor 0.31.0，使用启用 containerd 镜像存储的 Docker。构建时需可访问依赖源。录像核对使用 `ffmpeg`，可通过 `FFMPEG` 指定可执行文件。以下命令只预览题面和运行无模型对照。请使用新的作业名。内置 nop 立即返回。为确保监控器有机会采集主容器，复跑命令和 CI 仅给 nop 附加一个[测试钩子](../../../ci_checks/nop_sampling.py)，在 Agent 结束后、封存前等待 10 秒。该钩子不操作游戏，不读取监控数据，也不改变任务或正式作业的时限。

```bash
harbor run --game-suite minimetro --standard --for-agent-type coding --list
harbor run --game-suite minimetro --standard --game-network restricted \
  -i minimetro-classic-i01-standard -c configs/harbor/codex-deepseek.json --show-instruction
for agent in oracle nop; do
  hooks=()
  if [ "$agent" = nop ]; then hooks=(--plugin nop_sampling:NopSampling); fi
  PYTHONPATH="$PWD/ci_checks" RCB_LIMITS_ENFORCE=1 harbor run "${hooks[@]}" \
    --game-suite minimetro --standard \
    --game-network restricted --game-agent-type coding -i minimetro-delta-i05-standard \
    -c "configs/harbor/$agent.json" --plugin game_harbor:GameRecords \
    --jobs-dir "$PWD/jobs" --job-name "metro-$agent" -y
done
python ci_checks/check-minimetro.py jobs/metro-oracle jobs/metro-nop
```

正式作业使用各自的单 Agent 配置，每任务一次尝试且禁用自动重试。按[工具准备说明](../../../configs/harbor/README.md)预装相应工具。[Mini Metro 的 Claude Code 配置](../../../configs/harbor/minimetro-claude-deepseek.json) 每局最多 200 轮，不设美元上限。Codex 配置沿用自身的工具设置，不限制回合数。两者均受 600 秒墙钟和游戏决策上限约束。请记录各 Agent 的工具和交互限制，分别配置模型服务的认证和地址。以下示例会调用模型并产生费用。用新作业名运行，保留 jobs/prepared 供检查锁文件。排名脚本重建 game-report，读取各局 final.json 独立复核，打印 JSON 并可新建 CSV。

```bash
RCB_LIMITS_ENFORCE=1 harbor run --game-suite minimetro --standard --game-network restricted --game-agent-type coding \
  -c configs/harbor/codex-deepseek.json --plugin game_harbor:GameRecords \
  --jobs-dir "$PWD/jobs" --job-name metro-codex -y
RCB_LIMITS_ENFORCE=1 harbor run --game-suite minimetro --standard --game-network restricted --game-agent-type coding \
  -c configs/harbor/minimetro-claude-deepseek.json --plugin game_harbor:GameRecords \
  --jobs-dir "$PWD/jobs" --job-name metro-claude -y
python scripts/rank_minimetro.py jobs/metro-codex jobs/metro-claude --csv jobs/metro.csv
```

## 原生回归

上游 demonstrator 只在离线生成参考动作时读取真值。先在三站间拖线，再配机车和车厢，随后等待至终局。回放程序只能调用 GameClient。40 局共 43,179 步、764 人，均值 19.1。该数据只用于验证引擎，不能作为视觉 Agent 实力或地图难度依据。

[原生摘要](../../tests/benchmarks/minimetro/native.json) 每行记录步数、送达数及轨迹 SHA-256。轨迹是紧凑 JSON 数组，首项为初始 CHW 像素字节的 SHA-256，第二项为逐步记录数组。每步依次记录整数动作三元组、CHW 像素哈希、浮点增量、结束和截断布尔值、模拟毫秒和累计送达。常规测试覆盖全部初始状态和每图一条完整轨迹。使用以下命令复查全部轨迹。

```bash
python ci_checks/check-games.py
docker build -f game_first_exam/tests/envs/minimetro.Dockerfile -t game-tests:minimetro .
docker run --rm -e MINIMETRO_FULL=1 -v "$PWD:/repo:ro" game-tests:minimetro bash game_first_exam/tests/run.sh minimetro
```
