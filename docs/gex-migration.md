# 六组原生游戏接入验收

本分支以 `a95d802` 为主线基准，使用 Harbor 0.31.0。服务器的适配器、评测任务和已发布套件同步后移入公共框架。扩展部分共 13 个套件、92 道去重任务，整个分支共 136 道任务。Neural MMO 服务器上的额外重复实验不属于本次套件。

## 接入与边界

- 标准任务通过公共 `GameClient`、服务端和独立评分器。接入在可信注册表声明 `label`、`schema` 和 `contract`。父子任务前缀的重叠必须显式声明，以更具体的前缀选择任务。
- 所有新增任务声明支持 `coding`。它经 Python 传递合法动作和观测，支持批量策略代码。卡牌、Neural MMO、AgenticSTS、Vending-Bench 和 PuzzleJAX 以结构化或 ASCII 观测执行。LOLPlay 的动态截图、绝对像素和按键由编码 Agent 通过存图工具查看及操作，原生时间独立推进。现有直接模型和 CUA 入口需要自己的观测、动作与计时契约。
- LOLPlay 的合同复用公共客户端、镜像绑定和封存检查，另行校验跨机原生实时协议。只有可信 simulator 能挂载一个已启动的只读 Unix socket。路径、挂载目标与权限在启动前及 Compose 合并后校验。Oracle 运行使用受限网络和独立离线 verifier。
- 回放与轨迹由可信游戏或公共运行时产出。卡牌保留公开观测和原生步用时。Vending-Bench 收集文本轨迹、最终状态和资源监控。AgenticSTS 的录像由游戏宿主保存。Harbor 原生作业、试次、日志及验证器结果保存在作业目录。

## 评分与专项检查

| 游戏 | 原生实现和分数 | 特殊约定 |
| --- | --- | --- |
| LLM4CardGame | 校验 RLCard 1.2.0 及 DouZero 的发牌、合法动作、终局、收益。完整多局用私有种子，记录实际手数与原生收益。 | 公共种子的单手套件用于测试。斗地主农民模式由一个 Agent 负责两个农民，程序记忆共享，每次观测仍限于当前座位允许的信息，作为单独的评测条件。分角色汇总胜率，UNO、扑克和 Gin Rummy 保留各自原生收益尺度。 |
| Neural MMO | 两套引擎分别固定到 2.0.2 与 2.1.2。验算状态、收益、合法动作和终局。 | 原生分按任务家族聚合。团队题提供己方观测，Sandwich 的对手是原生 Random。 |
| AgenticSTS | Slay the Spire 2 v0.111.1 和 Mod 0.5.5-gameexam.3。每种条件使用同一组 10 个初态。完整的 Silent/A0 原生胜局计 1。 | 记忆条件分别汇总。保持 Mod 补丁及其上游摘要。 |
| LOLPlay | 凯特琳达到 30 补刀计 1。赛恩在原生计时达到 600 秒时按最大生命值是否达到 2000 判分。 | Windows 宿主保留原游戏和真实时钟。评测最多接受 100 次输入。冻结实例里 `seed=0` 是框架占位符。 |
| Vending-Bench | 固定的 Prosus 引擎负责资金、工具、库存与日龄。经营完成且未破产时主分为非负银行余额。 | 框架预算 4 小时，原生 30 模拟日。接口给出文本观测与工具反馈。 |
| PuzzleJAX | 锁定的 JAX PuzzleScript 引擎决定原生胜利、即时奖励、强制重开和终局。 | 100 个动作内以原生胜利计分。Atlas Shrank 启动时用冻结输入预编译，丢弃编译试步结果。Agent 与监控等待服务健康，随后使用原生初态。 |

## 本轮验证

| 检查 | 结果 |
| --- | --- |
| `python ci_checks/check-games.py` | 136 道任务的套件、镜像摘要、协议、资源和隔离检查通过 |
| 公共与 Harbor 回归 | `bash game_first_exam/tests/run.sh common` 通过。 `python game_first_exam/tests/test_game_harbor.py` 58 项通过 |
| 锁定引擎回归 | LLM4CardGame 单手 8 项、多局 9 项、Neural MMO 两版各 7 项、PuzzleJAX 3 项、AgenticSTS 16 项接口测试、LOLPlay 8 项离线测试 |
| Vending-Bench 参考局 | Harbor 0.31.0，506 次调用，经营完成 30 日，余额与独立评分均为 3302.96，分数有效。轨迹与资源监控均已收集。 |
| LOLPlay 跨机协议参考局 | Harbor 0.31.0，2 次输入，离线测试夹具的 30 补刀由独立评分器判为 1 分。资源监控和两条动作记录齐全。 |
| Atlas Shrank 首步 | 服务器上的 CPU 容器，从固定初态完成原生编译约 135.12 秒。首个可见动作 0.05 秒，独立验证通过。 |

售货机最小运行入口，使用单独的输出目录。

```bash
harbor run --game-suite vending-bench --standard \
  -c configs/harbor/oracle.json --plugin game_harbor:GameRecords \
  --jobs-dir ../review-runs --job-name vending-reference -y
```

### 本轮作业证据

服务器验证目录保留原始 Harbor 作业、轨迹和监控记录。Vending-Bench 的 `vending-final` 和 LOLPlay 的 `lolplay-bridge-final` 均执行了受限 Docker 作业及独立 verifier。两个作业的 `verifier/metrics.json` 摘要分别为 `5b6b5584af50a18d88a3c3a7652c4bed382f08c5f13921abf40eaaa4f5d01f31` 和 `6df1c49e0e6cc95c7f4e2308f8e8a2f65ea911970b3cad5e6805a8c1624bb759`。

### 历史真机证据

AgenticSTS 的历史作业保留 Mod 0.5.5-gameexam.3 的十个初态复核、23 步 Boss 回归和 11 步 Oracle 原生失败。Oracle 的 Harbor 结果、独立评分和动作轨迹一致，评分有效，基础设施错误为 0。原生录像是 1280×800 H.264，2461 帧。该作业使用历史 Harbor 环境。下列原始文件保留在服务器上的 `AgenticSTS/runs/new/sync-harbor-native-completion-v2-20261214/oracle` 所引用的试次与录像目录。

| 文件 | SHA256 |
| --- | --- |
| 试次 `result.json` | `9006880fa61cf62f2258aff2da7ca59162ae07cbd080534cb5cb2a2d1b8fa198` |
| `verifier/metrics.json` | `00d40265b11493727aa9069194699111628b736aa7cde0d7817c2c37095de210` |
| `episode.jsonl` | `7525b650a1da42ef4335fed4c0d88ebe9820316d25f625353c1daa818dd2f9cb` |
| `game.mp4` | `d01d0c3044a441e443b34bc0e49b290b0464bfb6e505849e5ef4ee113279f341` |

LOLPlay 的旧 Windows 冒烟记录完成了游戏截图、单次输入、评分及退出，账号当时使用幽灵疾步和治疗术。新版固定技能的商业客户端运行待另约。AgenticSTS 的同样配置在新版 Harbor 中的真机复跑也待补充。本轮无需模型实测。
