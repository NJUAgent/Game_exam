# Catan SDK v3.0.2

[正式试卷](../../../configs/game_suites/catan-exam.toml) · [题面](../../tasks/catan-sdk/catan-sdk-program-i01-standard/instruction.md) · [冻结参数](../../tasks/catan-sdk/catan-sdk-program-i01-standard/tests/instance.json)

每次 Harbor 作业给模型 1,800 秒编写一个 Python 控制器。交卷后使用同一份程序打 80 场四人局。完整试卷需三份独立作答，共 240 场。v3.0 更换了对手、棋盘和分组权重。不同版本的成绩不能混用。

## 构建与检查

在仓库根目录按项目说明安装 Harbor 0.31.0。第一条命令列出题单，无需模型或游戏引擎。首次运行前请执行第二条命令，用 Docker BuildKit 构建固定版本的本地镜像。

```bash
harbor run --game-suite catan-exam --standard --list
python game_first_exam/benchmarks/catan_sdk/engine.py
```

下列命令在 Harbor 中运行一份示例程序，检查交卷、对局、回放和判分。示例直接使用 SDK 的 BasicPlayer，成绩仅用于验收。

```bash
harbor run --game-suite catan-exam --standard -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --job-name catan-probe
```

使用主干的受限网络与模型配置。仅由 Harbor 按当前模型配置授权 API 主机。

## 棋盘、席位和规则

- 使用 [SirjanK/catan-sdk](https://github.com/SirjanK/catan-sdk/tree/ee0632d7d03847f0f652c5723fba12b03115906e) 的 CatanEngine、玩家视图和原生机器人。SDK 作为单独的构建依赖。SDK 负责发牌、掷骰、交易、行动合法性、原生回退、真实胜利点和胜者判定。玩家可以看到公共棋盘，无法看到其他玩家的资源明细或发展牌内容。
- C 是本试卷的 [CityBot 1.0.0](city_bot.py)，基于 SDK 的 DevCardBot，使用自己的手牌和公开的玩家视图规划布局、城市、发展牌和交易。D 和 H 分别是 SDK 的 DevCardBot 和 HeuristicBot。模拟器核对 CityBot 文件的 SHA-256，SDK 版本由提交号锁定。组名只表示成员构成。记录中 `order` 从 0 到 3 号位列出真实顺序，X 表示考生。

| 对手 | 每张棋盘局数 | 每个考生座位局数 | 总局数 | 权重 |
|---|---:|---:|---:|---:|
| CCC | 4 | 8 | 32 | 40% |
| CCD | 2 | 4 | 16 | 20% |
| CCH | 2 | 4 | 16 | 20% |
| DDC | 2 | 4 | 16 | 20% |

- 所有程序使用同一份[赛程](instance_schema.py)。出卷时另抽取八张未参与策略调试的棋盘并锁定种子和布局摘要。公开的 30000 仅标识版本，与棋盘种子无关。每张棋盘打十场，考生每个座位各打二十场。混合组每两张棋盘覆盖全部座位，单独那名对手在每个座位各出现四次，顺次间隔一、二、三个座位的场次分别为 5、6、5。机器人用棋盘种子和自身座位初始化。
- 原生开局为蛇形轮选，布局后每人 2 VP，随后 0 号先行动。原生终局目标为 10 VP，隐藏胜利点牌计入总数。至多执行 500 个玩家回合。无胜者到达上限时，SDK 终局记录中的回合计数已递增到 501。

## 提交与隔离

- 每次启动全新会话，禁止恢复历史会话、挂载源码仓库、以往答案或作业记录。开发容器和执行器从独立基础镜像复制 SDK 的公共接口、引擎、依赖及 BasicPlayer。对手实现留在模拟器。受限模式下，开发容器只能访问授权的模型端点和本局模拟器。
- 开发时只能读取公开的 `/spec`，隐藏比赛由 Harbor 结束作答后触发。收卷器只传送最后保存的普通文件 `/app/output/solution.py`。模拟器核对提交摘要，通过 Unix socket 向独立的断网 worker 请求动作。实例、回放和分数不会回传给作答容器。隔离范围是参评进程，有仓库或评测主机权限的维护者仍可审计冻结配置和对手代码。
- 每局使用新的非特权进程、只读提交卷以及独立的 64 MiB 内存临时目录。worker 禁止创建网络连接，模拟器在收卷后仅允许新建本地 Unix 套接字。每局关闭时回收进程组和临时目录。
- 初始化和每次决策限 0.5 CPU 秒，包括状态重建和动作对象转换。每次请求给控制器共 30 秒实际响应时间，首次包括模块加载，单条 JSON 回复含换行最多 1 MiB。SDK 注释中的交易限时只有配置可选的分阶段计时时才适用。此处所有回调统一使用 worker 限时。
- 缺交、程序异常、回调超时或无法解析为 SDK 动作的回复使对应场次无效并得零分。格式正确但不合法的行动仍由 SDK 处理。基础设施或当局完整原生记录的故障使答卷作废。模拟器的 43,200 秒收卷上限和 600 秒独立判卷上限不增加作答时间。

## 评分与证据

每场胜局 100 分。未胜或达到回合上限时，得分为 `25 × (最终 VP − 2) ÷ 8`，限制在 0 至 25 分之间。每组按计划场次取均值，无效局得零分并保留在分母中。四组按表中权重汇总，等价于 80 局等权平均。总体和各组分别报告胜场、负场、封顶局、无效局及胜率。胜率按实际胜场数除以计划场次计算。平均 VP 和名次只统计完成的对局，没有完成对局时填零。单份 `success` 表示 80 局全胜。

模拟器和独立验证器都会核对原生记录中的棋盘布局、种子、四人顺序、布局后 VP、胜者、名次、最终 VP 和回合数。验证器从逐局记录复算分数并核对回放摘要。原始回放存放在 `artifacts/evidence/replays/`，可选录像渲染与评分分离。

## 正式运行

按[配置说明](../../../configs/harbor/README.md)准备模型凭据。以下命令会产生模型费用。三轮使用同一配置，各用独立作业名。

```bash
for round in 1 2 3; do
  harbor run --game-suite catan-exam --standard \
    -c configs/harbor/codex-deepseek.json --plugin game_harbor:GameRecords \
    --job-name "catan-r$round" || exit 1
done
```

## 正式评分

- **整卷成绩**　每份程序打 80 场，CCC、CCD、CCH、DDC 分别占 40%、20%、20%、20%。3 份独立答卷共 240 场，整卷取三份成绩的算术平均。
- **公共报告**　`exam_score` 已包含该份程序的四组权重。`success` 表示 80 局全胜。评分脚本的 `attempts` 列出分次成绩。

在仓库根目录运行[评分脚本](score_exam.py)，传入同一配置、同一试卷版本的原始作业目录。当 `complete` 为 `true` 时，读取顶层的 `score_100`，结果保留一位小数。`null` 表示尚无正式成绩。

```bash
python game_first_exam/benchmarks/catan_sdk/score_exam.py \
  jobs/catan-r1 jobs/catan-r2 jobs/catan-r3
```

保留原始作业和锁文件。允许同时传入环境作废记录与补测，作废记录列入 `void`，不占三个名额。超出 token 预算而被判失格的尝试计零。`weights_pct` 列出各组百分比权重。`observed` 和 `by_opponent` 汇总已验证且未失格的游戏，各组均分保留加权前的数值。

## Harbor 0.31.0 接入

本卷 v3.0.2 的 1 个任务声明 `coding`。1,800 秒写 Python 控制器。交卷后对 80 个四人局逐次回调，单一程序贯穿整份排期。 使用独立程序执行器。截止后主容器停止，GameDockerEnvironment 通过公共封存目录检查取出单个常规文件。模拟器计算文件摘要，执行器只读封存副本。开发容器与模拟器不共享可写目录，收卷无需外网。

使用受限网络。正式汇总校验准备副本和冻结源卷的摘要，按本卷规则计分。历史作业与本版分开统计。

```bash
harbor run --game-suite catan-exam --standard --for-agent-type coding --list
harbor run --game-suite catan-exam --standard -l 1 -a codex --show-instruction
```

以下回归检查不调用模型。

    python game_first_exam/tests/test_exam_binding.py
    python game_first_exam/benchmarks/catan_sdk/test_exam.py

### 收卷与独立验分

模拟器完成收卷后，用 episode_evidence.py 对 episode.jsonl 和 final.json 计算 SHA-256。独立验分器先核对这两份文件、冻结实例、请求编号、动作步序、累计奖励和自动结算边界，再按本游戏的规则计分。缺失或不一致的证据按基础设施错误处理。摘要用于检查可信模拟器交付过程中的完整性，无法认证被整体替换的模拟器。录像用于复查，编码失败不影响原生得分。

### 固定输入复核（v3.0.2）

基于 `main@a95d802a`，`python ci_checks/check-games.py` 与 Harbor 0.31.0 的 `coding` 入口检查均通过。用固定动作或程序运行 1/1 题，未调用模型 Agent。已完成的试次均核对了资源监控记录、独立验分和录像。

提交仓库示例程序。80 局中赢得 2 局，逐份复核 SDK 原生回放中的座位、胜者、胜利点和回合数。观战器录像按局抽帧。

| 任务 | 种子 | 过程 | 判分字段与结果 | 录像 |
|---|---:|---|---|---|
| `catan-sdk-program-i01-standard` | 30000 | 80 局，原生终局 | `exam_score` = 11.875 | 验分回放 1440 帧 |
