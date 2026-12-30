# Hallucinating Splines 接入自检

本次检查覆盖 [HSplines v1.1.1](../configs/game_suites/hsplines.toml) 的两个 standard 任务。基线为 Game Exam `a95d802`，使用 Harbor 0.31.0、Docker 29.1.3、Linux amd64。只运行固定参考策略 Oracle 和空操作对照 NOP。本轮不调用模型，不据此判断模型能力、调参预算或宣布开放正式评测。

[v1.1.1 监控采样复验](#监控采样复验)记录了新版独立验分器的改动。前两阶段保留当时的运行记录。

## 入口、题面和交互

| Task | Agent 类型 | 种子 | 期限 | 命令上限 | 墙钟 | 源任务 DIGEST 前 12 位 |
|---|---|---:|---:|---:|---:|---|
| [Starter](../game_first_exam/tasks/hsplines/hsplines-starter-i01-standard/instruction.md) | coding | 42 | 12 个月 | 256 | 1,200 秒 | `fef1e8370596` |
| [Waterfront](../game_first_exam/tasks/hsplines/hsplines-waterfront-i01-standard/instruction.md) | coding | 123 | 120 个月 | 1,024 | 1,200 秒 | `9d7e8f3b52ef` |

两关均要求 Agent 编写程序，用公开 Python 客户端解码 120×100 地块，读取统计、历史和动作反馈，提交包含坐标的文本命令。当前 [直接交互入口](../configs/game_agents.toml) 要求枚举动作，`direct_llm` 使用局部裁剪，`direct_vlm` 使用 RGB。`cua` 和 `cua_viewer` 要求随墙钟推进的画布。两关的 `public-city-v1` 无图像，按动作推进，故仅声明 `coding`。局后录像不提供给玩家。

两关均预览受限网络下的实际题面，核对了规则、[离线手册](../game_first_exam/benchmarks/hsplines/city_manual.md)、地图索引、动作语法、失败反馈、评分和截止规则。每局 20,000 资金，不可重开。读取、编程、等待都计入墙钟，读取不扣命令。非法语法或过期步号不执行，合法但建造失败仍扣一步，最多 50 个放置的批处理计一步。只有 `advance 1..24` 推进日历，末次裁至剩余月份。按推进结束时的余额累计零资金月数，正余额清零，累计至少 12 个月即破产，优先于同月到期。最后一条命令正常到期仍算完成。

[注册表](../configs/game_benchmarks.toml) 提供 label、schema 和 contract。[专用校验](../game_first_exam/benchmarks/hsplines/contract.py) 复用公共客户端协议、镜像绑定及封存顺序检查，额外限定封存后生成慢放录像的命令、超时及产物目录。先封存监控、停止主容器进程，再封存模拟器。录像失败单独报告，不能改写成绩。两关已刷新任务摘要，主容器、模拟器和验分器均使用固定摘要的 `game-files 0.7.3`。游戏运行文件沿用 `hsplines-files 1.2.0`，宿主机上的 contract 无需打入镜像。

## 上游一致性

[上游提交 bd2ba29](https://github.com/DunnWithAI/hallucinating-splines/tree/bd2ba292f3b73721b0b09b0aab7e2671742bd90c) 的源码包 SHA-256 为 `fdfb29ceae85f1648be13863b2d1e941f3a021d373b8fbe2cebe848421228a98`。[构建脚本](../game_first_exam/benchmarks/hsplines/build_engine.py) 固定 Node 22.16.0、esbuild 0.25.12 和源码校验值。[桥接层](../game_first_exam/benchmarks/hsplines/bridge.ts) 调用上游 [CityDO](https://github.com/DunnWithAI/hallucinating-splines/blob/bd2ba292f3b73721b0b09b0aab7e2671742bd90c/worker/src/cityDO.ts) 和 [HeadlessGame](https://github.com/DunnWithAI/hallucinating-splines/blob/bd2ba292f3b73721b0b09b0aab7e2671742bd90c/src/headlessGame.ts)，保留地形生成、建设、供电、需求、税费、破产和评分。每月 64 个引擎阶段，`tick(12)` 表示一年，`cityTime` 增加 48。

另从上游源码独立编译 HeadlessGame 和 seededRandom，按相同种子运行两份参考轨迹。直接调用原生放置方法展开电线、分区和道路，逐年推进，对照初态及每条命令后的全部 12,000 个地块、完整公开统计和人口普查历史。Starter 6/6、Waterfront 15/15 个快照一致。逐步人口增量与返回奖励一致，两关分别在第 5 和 14 条命令到期。该对照覆盖参考轨迹。自动配套、部分失败、空城、年度结算、破产、提前结束、命令耗尽及故障另有[专项回归](../game_first_exam/tests/test_hsplines.py)。

离线适配关闭云端存档和请求限流，移除账户、跨城、额外拨款和灾害管理接口。固定进程随机流，缓存只读观测以免重复查询改变人口差值。矩形越界在绘制前拒绝。时间上限与单局限制由套件施加。录像为地块示意图，未复刻网站界面。差异详见[套件说明](../game_first_exam/tasks/hsplines/README.md)。

## 验分及排行

独立 verifier 读取封存终局，校验实例、时间、余额和终止条件。人口按 `20 × (resPop + 8 × (comPop + indPop))` 复算，并与原生人口及逐步奖励总和核对。城市分直接取引擎的 0–1,000 分，校验与原生统计一致，余额不另加分。完成期限且未破产得 1，否则得 0。基础设施故障按无效处理。

[榜单](../scripts/hsplines_rankings.py) 只收完成期限且逐局审计完整的城市。同图人口、城市分分别降序，采用 1、1、3 并列规则。推进到期的空城可以按 0 人、500 分入榜，零动作提前结束不能入榜。两图的地图与期限不同，保留四张独立榜单，无百分制归一化和跨图总排名。公共报告使用人口作为主指标，其 family macro 不作套件排名。比较时保留任务内容和运行设置，允许冻结副本中的 Agent 身份不同。作业级镜像覆盖率仍由 GameRecords 单独报告。

## 第一阶段自检与复现（v1.1.0）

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

## 公开客户端最小运行记录

在 `7afb6a8` 上按 Dockerfile 和固定的 FILES.json 校验并提取各端文件。分别启动 HTTP 游戏服务、公开客户端、独立的 `grade.py` 及封存后的慢放生成程序。Oracle 运行题目自带的参考解，NOP 启动后不发送动作。下表来自 4090 的分进程检查，未经过 Harbor 容器调度，不能用于证明 Docker 隔离和监控覆盖。

| 地图 | 对照 | 终止原因 | 命令 | 月份 | 人口 | 城市分 | 资金 | 完成奖励 | 原片帧数 / 慢放秒数 | 轨迹 SHA-256 前 16 位 |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| Starter | Oracle | native_terminated | 5 | 12 | 200 | 785 | 16,558 | 1 | 6 / 27 | `570792206db28c0f` |
| Waterfront | Oracle | native_terminated | 14 | 120 | 800 | 773 | 16,694 | 1 | 15 / 54 | `706c544e2846e07b` |
| Starter | NOP | agent_finished | 0 | 0 | 0 | 500 | 20,000 | 0 | 1 / 6 | `d69f8704c542a700` |
| Waterfront | NOP | agent_finished | 0 | 0 | 0 | 500 | 20,000 | 0 | 1 / 6 | `82f1d4526cdf4f31` |

4/4 局重放检查了初态、逐步奖励、状态摘要、终局和验分指标。8/8 段视频完整解码。慢放时间线中的指令、月份、人口、城市分和资金逐步一致，海报均为 1920×1080。轨迹中包含实际时间，每次复跑文件摘要可能不同。

## Harbor 容器检查（v1.1.0）

已检查两关生成的受限任务副本。主容器和独立验分器的环境基线均为 `no-network`，固定策略执行期仅放行 `sim`。主容器移除 `NET_RAW`，只读挂载 `/run/rcb-limits`。模拟器位于隔离内网，独立 verifier 无外网。主容器配置为 1 CPU、1 GiB、256 个进程或线程和 2 GiB 新文件预算，模拟器为 1 CPU、1 GiB、128 个进程或线程。监控服务单独运行，无网络，按公共协议使用宿主 PID 和 `SYS_PTRACE`。监控默认每 5 秒采样，设置 `RCB_LIMITS_ENFORCE=0` 时只报告额外资源检查的结果。未采样不能当成零消耗。

首个 Harbor 作业在构建主镜像时超时，未产生计分局。预构建期间也出现过主镜像、模拟器和 verifier 构建超时，重试后完成。未调整任务计时、命令上限、资源或评分规则。以下两组使用同一份 `7afb6a8` 运行代码，均通过 Harbor 原生入口选择 `coding` 和 `restricted`，各任务每个作业只尝试一次。

- `oracle2`、`nop2` 使用 containerd 镜像存储，原样构建冻结 Dockerfile，作为本次验收依据。
- `oracle3`、`nop3` 使用经典镜像存储作为独立对照。该存储不能按摘要直接引用本地生成的文件镜像，构建副本将引用解析为已核对 OCI 摘要和本地镜像 ID 的别名。任务源码及运行参数保持一致。两组单独验分，不合并为额外参赛者。

| 作业 | Harbor trial | 步数 / 月份 | 人口 / 城市分 / 资金 | 奖励 | 监控样本 | 原片帧数 / 慢放秒数 | 轨迹 SHA-256 前 12 位 |
|---|---|---:|---:|---:|---:|---:|---|
| oracle2 | `hsplines-starter-i01-standard__XvZhLB7` | 5 / 12 | 200 / 785 / 16,558 | 1 | 3 | 6 / 27 | `2c79ddd4aed3` |
| oracle2 | `hsplines-waterfront-i01-standard__7UFEgfu` | 14 / 120 | 800 / 773 / 16,694 | 1 | 3 | 15 / 54 | `42fe209d0822` |
| nop2 | `hsplines-starter-i01-standard__B5QkhSm` | 0 / 0 | 0 / 500 / 20,000 | 0 | 4 | 1 / 6 | `d69f8704c542` |
| nop2 | `hsplines-waterfront-i01-standard__mj6E85s` | 0 / 0 | 0 / 500 / 20,000 | 0 | 3 | 1 / 6 | `82f1d4526cdf` |
| oracle3 | `hsplines-starter-i01-standard__eo3teBu` | 5 / 12 | 200 / 785 / 16,558 | 1 | 4 | 6 / 27 | `d7addfd178cc` |
| oracle3 | `hsplines-waterfront-i01-standard__W4kf98h` | 14 / 120 | 800 / 773 / 16,694 | 1 | 4 | 15 / 54 | `84ad3a928f15` |
| nop3 | `hsplines-starter-i01-standard__RQLoqrG` | 0 / 0 | 0 / 500 / 20,000 | 0 | 3 | 1 / 6 | `d69f8704c542` |
| nop3 | `hsplines-waterfront-i01-standard__gkqxkta` | 0 / 0 | 0 / 500 / 20,000 | 0 | 3 | 1 / 6 | `82f1d4526cdf` |

两种构建方式下，同图同策略的冻结任务摘要、初态、每条命令、状态摘要、人口增量、终局指标和奖励一致。每局核对 Harbor 的 lock、result、封存终局、verifier 的 metrics 与 reward，以及 GameRecords 镜像记录。逐步重放并完整解码 16 段录像，指令序列、时间线、资金、人口和城市分与轨迹一致。

4 个作业均为 `complete`，8/8 局有效，8/8 局有主容器监控样本。主容器实际挂载仅有日志目录与只读资源信息，未挂载 Docker 套接字，无特权或宿主网络、宿主 PID。运行中的容器与受限网络证据一致，主容器网络按“禁止联网 → 仅 sim → 禁止联网”切换。独立 verifier 全程断网。采样中未观察到资源违规，未测试额外强制处罚或真实模型的长期负载。

两组各自按图运行双榜。两关 Oracle 均到期且各榜第 1，NOP 均为零动作提前结束，只列入 `unfinished`。分别复制 Oracle 作业，仅改 Starter 的 `verifier/reward.json`，将 `primary_score` 从 200 改成 201。两次均报告 `inconsistent_evidence`，该局从两榜排除，Waterfront 不受影响。缺局标为 `missing_trial`，重复作业被拒绝。以上检查未修改原始作业。

## 第二阶段复验 · 双榜入榜资格

在 `ff6acabb` 上复制两组 Oracle 作业，分别删除 Starter 或 Waterfront 的 `verifier/resource_limits.json`。原脚本已报告 `resource_record_missing_or_inconsistent`，该局仍在人口榜和城市分榜各排第 1。排序只检查了游戏是否完成。

修复后，两张榜在排序前共用同一批合格试次。只有完成期限、验分一致、逐局审计明确通过且无证据缺口的城市可以入榜。额外资源处罚关闭时仍须保留监控。脚本复用公共监控校验，核对封存状态、资源配置和样本数。缺少审计证据的有效成绩保留在 `audit_incomplete`，记录原生指标和缺口，不带 `rank`。单局的 `completed` 表示游戏是否完成，任务汇总的 `completed` 只计入榜局，`expected` 仍包含全部计划局。

| 只在作业副本上修改一项 | 用例数 | 结果 |
|---|---:|---|
| 删除验分器资源记录、采样数置零、两处奖励同步标记监控缺失、Agent 版本设为 unknown | 2 组 × 2 图 × 4 项 | 16/16 从双榜排除。每次同作业另一图的结果保持不变 |
| 保留验分器记录，单独移除监控目录下的 `summary.json` 或 `samples.jsonl` | 2 图 × 2 项 | 4/4 仅保留无名次诊断 |
| 模拟来源不明的模型网络授权 | 2 图 × 1 项 | 2/2 记录 `network_grant_source_unknown`，均不入榜 |

将缺口副本与另一组完整 Oracle 放入同一测试时，受影响的图只保留完整局且从第 1 名起排，另一图两局并列第 1。两组原始 Oracle 和 NOP 的入榜情况保持不变。奖励冲突、缺局、重复作业和 1、1、3 并列规则复查通过。复验使用已有 Harbor 0.31.0 作业和本地原生引擎，未调用模型或改动原件。

本轮执行 `python ci_checks/check-games.py`，46 个冻结任务通过。公共测试 116 项、Harbor 测试 59 项、HSplines 原生测试 17 项通过。

## 监控采样复验

### 问题与修复

在 `9d8b90f3` 上复制已有的两组 Oracle 作业，只把目标局的 `artifacts/var/rcb-monitor/samples.jsonl` 换成另一局相同条数的文件。跨图互换 4 次，同图跨作业替换 2 次，旧脚本均未报缺口，仍把目标局列为双榜第 1。原检查只核对条数、资源配置和公共监控可用性，未核对采样所属的时间段及原始内容。

v1.1.1 的两关在独立验分器内生成 `verifier/hsplines.sha256`，记录 `final.json`、监控 `summary.json`、`samples.jsonl` 和 `events.jsonl` 的摘要。排名脚本按固定路径逐项复算，核对冻结资源配置、Harbor 试次和 Agent 执行时间、封存时段、采样顺序及主容器记录。复用公共监控函数计算峰值和违规项，与监控摘要、验分器记录和奖励对账。校验失败时双榜均排除该局，`audit_incomplete` 保留无名次诊断。游戏规则、奖励、动作预算和排名方式保持不变。

验收假设 Harbor 原始记录和独立验分器输出由评测方保管。校验文件没有外部签名。v1.1.0 只对 Harbor 锁定的旧版验分脚本摘要开放兼容读取，执行时间与资源复算，无法补证历史文件的逐字节一致性。删除新版校验文件不能触发兼容读取。跨版本混排会因任务摘要不同被拒绝。

### Harbor 0.31.0 复跑（v1.1.1）

使用受限网络、containerd 镜像存储和原始固定摘要构建。两轮 Oracle 和一轮 NOP 共 6 局，3 个作业均为 `complete`。每局有 3 条采样、4 项校验值。两轮 Oracle 独立计榜时各为第 1，NOP 均列入 `unfinished`。合并两轮 Oracle 仅用于验证并列名次。

| 策略 | Starter 试次后缀 | Waterfront 试次后缀 | Starter 人口 / 城市分 | Waterfront 人口 / 城市分 |
|---|---|---|---:|---:|
| Oracle 第 1 轮 | `5SvQkPq` | `UZHy9xU` | 200 / 785 | 800 / 773 |
| Oracle 第 2 轮 | `Z4iS6MA` | `Tn3JB6D` | 200 / 785 | 800 / 773 |
| NOP | `gBh2WNX` | `jjGSYvP` | 0 / 500 | 0 / 500 |

另有一次构建因未加载 Buildx 插件而在试次前停止。首次启动容器后，Docker 守护进程无法读取挂载的 `limits.json`，两局被标为审计不完整并从双榜排除。上表为改用守护进程可见的工作目录后，用相同冻结任务重新运行的结果。

### 负对照

两轮 Oracle 的 4 个计分局分别在临时副本上执行以下 13 项修改，每次只改一局。运行 `python scripts/hsplines_rankings.py <作业副本>` 后，目标局的两张榜均为空，诊断记录不含 `rank`，另一图的结果与原件相同。混入完整局的对照中，完整局从第 1 名起排。原始作业文件摘要保持不变。

| 修改 | 用例 | 双榜排除 |
|---|---:|---:|
| 跨图换入整份采样、同图跨作业换入整份采样，两种情况均再测一次同步重算校验文件 | 4 × 4 | 16/16 |
| 换入单条采样、保留时间和峰值仅替换观测字段 | 4 × 2 | 8/8 |
| 删除校验文件、借用其他局的校验文件、事件文件或整组监控及验分器资源记录 | 4 × 4 | 16/16 |
| 整体移出试次时间范围、改变峰值、颠倒采样顺序，各自同步重算校验文件 | 4 × 3 | 12/12 |

新版 52/52 项通过，其中 8 次直接替换均保持采样条数一致。另对 v1.1.0 作业副本复验 38 项采样异常和上一轮的 22 项审计缺口，全部排除。奖励冲突、缺局与重复作业复验通过。静态检查覆盖 46 个冻结任务，公共测试 116 项、Harbor 测试 59 项、HSplines 测试 18 项均通过。
