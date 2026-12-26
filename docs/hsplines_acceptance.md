# Hallucinating Splines 第一阶段自检

本次检查覆盖 [HSplines v1.1.0](../configs/game_suites/hsplines.toml) 的两个 standard 任务。基线为 Game Exam `a95d802`，使用 Harbor 0.31.0、Docker 29.1.3、Linux amd64。只运行固定参考策略 Oracle 和空操作对照 NOP。本轮不调用模型，不据此判断模型能力、调参预算或宣布开放正式评测。

## 入口、题面和交互

| Task | Agent 类型 | 种子 | 期限 | 命令上限 | 墙钟 | 源任务 DIGEST 前 12 位 |
|---|---|---:|---:|---:|---:|---|
| [Starter](../game_first_exam/tasks/hsplines/hsplines-starter-i01-standard/instruction.md) | coding | 42 | 12 个月 | 256 | 1,200 秒 | `0da208c17b3b` |
| [Waterfront](../game_first_exam/tasks/hsplines/hsplines-waterfront-i01-standard/instruction.md) | coding | 123 | 120 个月 | 1,024 | 1,200 秒 | `812a0d516d9b` |

两关均要求 Agent 编写程序，用公开 Python 客户端解码 120×100 地块，读取统计、历史和动作反馈，提交包含坐标的文本命令。当前 [直接交互入口](../configs/game_agents.toml) 要求枚举动作，`direct_llm` 使用局部裁剪，`direct_vlm` 使用 RGB。`cua` 和 `cua_viewer` 要求随墙钟推进的画布。两关的 `public-city-v1` 无图像，按动作推进，故仅声明 `coding`。局后录像不提供给玩家。

两关均预览受限网络下的实际题面，核对了规则、[离线手册](../game_first_exam/benchmarks/hsplines/city_manual.md)、地图索引、动作语法、失败反馈、评分和截止规则。每局 20,000 资金，不可重开。读取、编程、等待都计入墙钟，读取不扣命令。非法语法或过期步号不执行，合法但建造失败仍扣一步，最多 50 个放置的批处理计一步。只有 `advance 1..24` 推进日历，末次裁至剩余月份。按推进结束时的余额累计零资金月数，正余额清零，累计至少 12 个月即破产，优先于同月到期。最后一条命令正常到期仍算完成。

[注册表](../configs/game_benchmarks.toml) 提供 label、schema 和 contract。[专用校验](../game_first_exam/benchmarks/hsplines/contract.py) 复用公共客户端协议、镜像绑定及封存顺序检查，额外限定封存后生成慢放录像的命令、超时及产物目录。先封存监控、停止主容器进程，再封存模拟器。录像失败单独报告，不能改写成绩。两关已刷新任务摘要，主容器、模拟器和验分器均使用固定摘要的 `game-files 0.7.3`。游戏运行文件沿用 `hsplines-files 1.2.0`，宿主机上的 contract 无需打入镜像。

## 上游一致性

[上游提交 bd2ba29](https://github.com/DunnWithAI/hallucinating-splines/tree/bd2ba292f3b73721b0b09b0aab7e2671742bd90c) 的源码包 SHA-256 为 `fdfb29ceae85f1648be13863b2d1e941f3a021d373b8fbe2cebe848421228a98`。[构建脚本](../game_first_exam/benchmarks/hsplines/build_engine.py) 固定 Node 22.16.0、esbuild 0.25.12 和源码校验值。[桥接层](../game_first_exam/benchmarks/hsplines/bridge.ts) 调用上游 [CityDO](https://github.com/DunnWithAI/hallucinating-splines/blob/bd2ba292f3b73721b0b09b0aab7e2671742bd90c/worker/src/cityDO.ts) 和 [HeadlessGame](https://github.com/DunnWithAI/hallucinating-splines/blob/bd2ba292f3b73721b0b09b0aab7e2671742bd90c/src/headlessGame.ts)，保留地形生成、建设、供电、需求、税费、破产和评分。每月 64 个引擎阶段，`tick(12)` 表示一年，`cityTime` 增加 48。

另从上游源码独立编译 HeadlessGame 和 seededRandom，按相同种子运行两份参考轨迹。直接调用原生放置方法展开电线、分区和道路，逐年推进，对照初态及每条命令后的全部 12,000 个地块、完整公开统计和人口普查历史。Starter 6/6、Waterfront 15/15 个快照一致。逐步人口增量与返回奖励一致，两关分别在第 5 和 14 条命令到期。该对照覆盖参考轨迹。自动配套、部分失败、空城、年度结算、破产、提前结束、命令耗尽及故障另有[专项回归](../game_first_exam/tests/test_hsplines.py)。

离线适配关闭云端存档和请求限流，移除账户、跨城、额外拨款和灾害管理接口。固定进程随机流，缓存只读观测以免重复查询改变人口差值。矩形越界在绘制前拒绝。时间上限与单局限制由套件施加。录像为地块示意图，未复刻网站界面。差异详见[套件说明](../game_first_exam/tasks/hsplines/README.md)。

## 验分及排行

独立 verifier 读取封存终局，校验实例、时间、余额和终止条件。人口按 `20 × (resPop + 8 × (comPop + indPop))` 复算，并与原生人口及逐步奖励总和核对。城市分直接取引擎的 0–1,000 分，校验与原生统计一致，余额不另加分。完成期限且未破产得 1，否则得 0。基础设施故障按无效处理。

[榜单](../scripts/hsplines_rankings.py) 只收完成局。同图人口、城市分分别降序，采用 1、1、3 并列规则。推进到期的空城可以按 0 人、500 分入榜，零动作提前结束不能入榜。两图的地图与期限不同，保留四张独立榜单，无百分制归一化和跨图总排名。公共报告使用人口作为主指标，其 family macro 不作套件排名。比较时保留任务内容和运行设置，允许冻结副本中的 Agent 身份不同。审计覆盖率单独报告。

## 自检与复现

| 检查 | 结果 |
|---|---|
| `python ci_checks/check-games.py` | 46/46 个冻结任务通过，套件和共享文件绑定通过 |
| `python ci_checks/check-video.py`、两个任务的 `task_conventions.py --check` | 46 题具有录像及收集声明，两个任务摘要和格式通过 |
| `bash game_first_exam/tests/run.sh common` | 116 项通过 |
| `python game_first_exam/tests/test_game_harbor.py` | 59 项通过，含不同 Agent 的同题比较、题面变更、不同预算、缺局和重复作业 |
| `python game_first_exam/tests/test_hsplines.py` | 16 项通过。首次冷启动遇到两个引擎读取超时，复跑及移除额外 Python 搜索路径后的复跑均通过 |
| 公开 HTTP 客户端 | 两关的只读示例、注释中的建造示例和七类命令均执行成功。抽查题面、规格和观测，未发现种子、状态指纹、参考轨迹或验分路径 |

在仓库根目录按 [Game Exam 安装说明](../README.md) 配置依赖。构建时需要联网，试次使用受限网络。保留 Harbor 创建的冻结任务副本及原始作业目录。

~~~bash
harbor run --game-suite hsplines --standard --for-agent-type coding --list
harbor run --game-suite hsplines --standard --game-agent-type coding --game-network restricted \
  -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --job-name hs-oracle -y
harbor run --game-suite hsplines --standard --game-agent-type coding --game-network restricted \
  -c configs/harbor/nop.json --plugin game_harbor:GameRecords --job-name hs-nop -y
python scripts/hsplines_rankings.py jobs/hs-oracle jobs/hs-nop
~~~
