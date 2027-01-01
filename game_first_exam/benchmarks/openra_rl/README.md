# OpenRA-RL v3.1.1

[试卷](../../../configs/game_suites/openra-rl-exam.toml) · [冻结任务](../../tasks/openra-rl/openra-rl-program-i01-standard/) · [题面](../../tasks/openra-rl/openra-rl-program-i01-standard/instruction.md)

编码模式下，模型在 1,800 秒内提交一份 Python 控制器。交卷后，每份程序在 Red Alert 的 Singles 地图上对战 Turtle、Normal、Rush 三种原生 AI，各用 9011、9029、9041 三个固定种子。三组按对手风格命名，等权计分。每次 Harbor 运行只收一份程序。正式成绩需要三次独立作答，共 27 场。旧版本成绩不能混用。

## 准备与验收

在仓库根目录按项目说明安装 Harbor 0.31.0。第一条命令列出题单，无需模型或游戏引擎。首次运行前请执行第二条命令，用 Docker BuildKit 构建固定版本的本地镜像。

```bash
harbor run --game-suite openra-rl-exam --standard --list
python game_first_exam/benchmarks/openra_rl/engine.py
```

通过下列命令检查真实交卷、离线执行、独立判卷和录像收集。oracle 在每一局部署基地车，确认建造场后主动投降，目的在于快速验证终局和收集。该程序不用于测量难度或报告模型成绩。

```bash
harbor run --game-suite openra-rl-exam --standard -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --job-name openra-rl-probe
```

可另用上游 OpenEnv WebSocket 客户端检查服务器连通性。两个容器只使用内部网络。重置后先发空动作启动观测流，拿到移动基地车的 ID 后发部署指令，等待建造场出现。此检查不计分。

```bash
compose=game_first_exam/benchmarks/openra_rl/compose.yaml
docker compose -f "$compose" up --pull never --no-build --abort-on-container-exit --exit-code-from probe
docker compose -f "$compose" down
```

## 原生引擎和复现边界

- 固定 [OpenRA-RL 0fa2239](https://github.com/yxc20089/OpenRA-RL/tree/0fa2239e9bb41711adb1094eaf9c97ba72ee7cb6)、[OpenRA de92f67](https://github.com/yxc20089/OpenRA/tree/de92f675141c8ceff6621417ce74f82497765698) 和 [评分库 7d806f1](https://github.com/yxc20089/OpenRA-RL-Util/tree/7d806f1bb0923333aadc769e945faae7575be058)。镜像使用上游构建依赖和资产下载流程，关闭排行榜上传。OpenRA-RL 和 OpenRA 按上游 GPL-3.0 许可使用。资产遵循各自的许可。
- [构建脚本](engine.py)固定引擎子模块并应用[小型源码补丁](exam-seed.patch)。评测进程给引擎传入 `OPENRA_EXAM_SEED`。服务器以此设置对局随机种子，地图和双方阵营沿用原生生成流程。AI 使用独立的本地随机流，其初值为对局种子与 `0x5A17ECAD` 异或。未设置该变量时保留原生随机行为。补丁还会在开局时刷新回放头，供首次控制前校验。
- 正式比赛在模拟器内通过原生 gRPC 驱动。默认 reset 只给占位观测。适配器发一次空动作启动流，确认地图与基地车，再把第一份真实观测交给程序。真实游戏时钟继续推进，主机调度和控制器速度仍会影响操作生效和截止 tick。固定开局不保证对局轨迹逐帧相同。
- 每场比赛在首次回调前读取原生回放的最后一个开局快照，核对地图 UID、RandomSeed、Multi1 的 rl-agent 与 Multi0 的指定 AI。比赛结束后核对地图、两个实际玩家和原生胜负。独立判卷器再次核对每份原生回放、其摘要、逐局指标、程序摘要与赛程。若思考期间对局已结束，原生读取线程会保存终局并停止。此时两种模式都从原生缓存取回有明确结果的最后一帧，仍须通过时限、tick 与原生回放检查。没有可核验终局的引擎或回放错误按同一场次重试一次，再失败则该份答卷无效。

## 编码模式的交卷和时间

作答容器和离线执行容器保留原生 SDK、单位数据和科技树。构建这两个容器时，[清理脚本](prepare_sdk.py)清空上游在线助手附带的提示词、预写对手攻略和示例战绩，覆盖源码目录与安装包两份副本。模拟器和判卷器使用原生游戏逻辑。作答期间仍可查阅公开资料，具体规则见题面。

交卷时由 Harbor 只转交最后保存的普通文件 `/app/output/solution.py`。主容器中安装的新依赖不会转入判卷环境。每场由新的非特权进程执行回调，提交目录只读，独立临时目录位于 64 MiB 的内存文件系统中，赛后清理。回调进程不能建立网络连接。单次回复在 30 秒内到达，含换行不超过 1 MiB。超时会关闭连接并终止该局进程组。程序缺交、异常、返回非法动作或超时的场次记零。

每个可信框架步骤对应一场比赛。每场从重置完成起计时，原生终局、30,000 tick（25 tick/秒）或实际对战 1,200 秒取最早者。恰好在上限到达的原生终局有效。跨过限制时取最后一份限内观测，记为 timeout，无胜利分。每次尝试另有 1,320 秒的引擎故障保护，包含初始化，不延长计分时间。9 场在交卷后串行评测，正常对战时限合计最多 3 小时，另计初始化、清理、重试和验证。

## 单场和单份计分

每场沿用上游逐局合成公式。胜利加 50 分。战损效率为 25 × 击毁价值 ÷（击毁价值 + 损失价值），分母为零时给 12.5 分。资产项为 25 × 剩余资产 ÷（剩余资产 + 10,000），现金不计。因而无交战的有效败局也可能保留部分分。非法回调直接记零，仍占一个场次。每组取三场均值，再取三组均值。单份的 `success` 表示九战全胜，和连续主分 `exam_score` 分开报告。

## 正式运行

按[配置说明](../../../configs/harbor/README.md)准备模型凭据。以下命令会产生模型费用。三轮使用同一配置，各用独立作业名。

```bash
for round in 1 2 3; do
  harbor run --game-suite openra-rl-exam --standard \
    -c configs/harbor/codex-deepseek.json --plugin game_harbor:GameRecords \
    --job-name "openra-r$round" || exit 1
done
```

## 正式评分

- **整卷成绩**　每份程序与 Turtle、Normal、Rush 各打 3 场，三组等权。3 份独立答卷共 27 场，整卷取三份成绩的算术平均。
- **公共报告**　`exam_score` 是单份程序的连续得分。`success` 表示该份程序九战全胜。评分脚本的 `attempts` 列出分次成绩。

在仓库根目录运行[评分脚本](score_exam.py)，传入同一配置、同一试卷版本的原始作业目录。当 `complete` 为 `true` 时，读取顶层的 `score_100`，结果保留一位小数。`null` 表示尚无正式成绩。

```bash
python game_first_exam/benchmarks/openra_rl/score_exam.py \
  jobs/openra-r1 jobs/openra-r2 jobs/openra-r3
```

保留原始作业和锁文件，可同时传入作废记录和对应补测。脚本检查任务版本、agent 配置、独立 trial 身份、胜率与分数的一致性。超出 token 预算而被判失格的答卷计零。环境故障保留在 `void`，不占三次名额。分组与整体的观察统计只含已验证且未失格的场次，报告胜负、平局、超时、非法回调数和胜率。

## 直接作答

直接文本模型在 12,000 秒的作答副本中在线打完同一九局赛程。只交付公开单位、经济、生产、地图和可见敌情，剔除 RL 空间张量。每次返回原生命令数组，超时或非法回复单局记零，换局清空历史。每局上限、回放核对和评分不变。在线对局时 `program_sha256` 记录可信回调桥的摘要，另存控制器摘要与模型锁。编码模式仍使用 1,800 秒开发和交卷后离线执行。

在仓库根目录预览，无需调用模型。正式作答沿用下方的独立验分和整卷重复次数。不同作答模式分开汇总。

```bash
for profile in codex-deepseek game-llm; do
  harbor run --game-suite openra-rl-exam --standard -l 1 \
    -c "configs/harbor/$profile.json" --show-instruction
done
```

[同题运行命令与比较边界](../../../docs/direct_play.md) · [固定控制器接口](direct_player.py)

## Harbor 0.31.0 接入

本卷 v3.1.1 的 1 个任务声明 `coding`、`direct_llm`。编码模式用 1,800 秒写 Python 回调。每份交卷后打 9 局，控制器读原生流。对局时钟为 25 tick/s，最多 30,000 tick 或 1,200 秒，另有故障保护。 使用独立程序执行器。截止后主容器停止，GameDockerEnvironment 通过公共封存目录检查取出单个常规文件。模拟器计算文件摘要，执行器只读封存副本。开发容器与模拟器不共享可写目录，收卷无需外网。

使用受限网络。正式汇总校验准备副本和冻结源卷的摘要，按本卷规则计分。历史作业与本版分开统计。

```bash
harbor run --game-suite openra-rl-exam --standard --for-agent-type coding --list
harbor run --game-suite openra-rl-exam --standard -l 1 -a codex --show-instruction
```

以下回归检查不调用模型。

    python game_first_exam/tests/test_exam_binding.py
    python game_first_exam/benchmarks/openra_rl/test_exam.py

### 收卷与独立验分

模拟器完成收卷后，用 episode_evidence.py 对 episode.jsonl 和 final.json 计算 SHA-256。独立验分器先核对这两份文件、冻结实例、请求编号、动作步序、累计奖励和自动结算边界，再按本游戏的规则计分。缺失或不一致的证据按基础设施错误处理。摘要用于检查可信模拟器交付过程中的完整性，无法认证被整体替换的模拟器。录像用于复查，编码失败不影响原生得分。

### 本版固定输入复测（v3.1.1）

基于 `main@a95d802a`，`python ci_checks/check-games.py` 通过。下表列出 Harbor 0.31.0 在受限网络下的样例。每局启用了资源限制，核对了监控、独立验分和录像帧数。直接作答使用固定回复代替模型请求。本轮未调用模型，样例分数仅用于复核。

| 入口 | 任务 | 步数 | 主分 | 监控样本 | 录像帧数 |
|---|---|---:|---:|---:|---:|
| `coding` | `openra-rl-program-i01-standard` | 9 | 12.5 | 3 | 900 |
| `direct_llm` | `openra-rl-program-i01-standard` | 9 | 12.5 | 25 | 900 |

步数按对局计。编程样例使用参考程序，直接作答样例通过实时回调发送固定命令。另按本页 Compose 探针运行，原生时钟从 tick 5 推进到 21 并完成基地部署。

### 历史版本的固定输入复核（v3.0.2）

基于 `main@a95d802a`，`python ci_checks/check-games.py` 与 Harbor 0.31.0 的 `coding` 入口检查均通过。用固定动作或程序运行 1/1 题，未调用模型 Agent。已完成的试次均核对了资源监控记录、独立验分和录像。

用 `solution/solve.sh` 的示例程序打完 9 局，逐局核查原生 `.orarep`、胜负和计分。程序部署后投降。按上文 Compose 命令使用正式实例复测，探针退出码为 0，Singles 地图从 tick 5 推进至 18，基地车成功展开。服务端关闭时记录了 `WebSocketDisconnect`。

| 任务 | 种子 | 过程 | 判分字段与结果 | 录像 |
|---|---:|---|---|---|
| `openra-rl-program-i01-standard` | 9011 | 9 局，原生终局 | `exam_score` = 12.5 | 验分回放 896 帧 |
