# MazeBench

[原生仓库](https://github.com/mazebench/MazeBenchEngine/tree/aad6806136751cd44843dd27245bc12d83842f20) · [冻结任务](../../tasks/mazebench/mazebench-connected-world-i01-standard/) · [试卷](../../../configs/game_suites/mazebench-exam.toml)

## 范围与复现

`mazebench-exam` 1.2.1 评测连通世界的一次连续探索。起点为 HxI，地图包含 256 个房间和 100 颗宝石。每次独立启动都从同一张地图开始。实例种子 0 表示固定世界，原生引擎没有随机重建地图。

模拟器按提交号和归档 SHA-256 固定上游，以 Node.js 22.22.2 运行 `BenchmarkGameRuntime`、原生 WASM 物理引擎以及 ASCII 和 Vision 渲染器。镜像只从上游复制运行目录和 MIT 许可，仓库不内置关卡或上游解法。首次构建需要访问 Docker 基础镜像、GitHub 和 PyPI。运行时不需要访问宿主源码或上游服务。

## 接口与差异

- Harbor 运行 coding agent。`bridge.mjs` 在模拟器私有目录中创建带完整性记录的原生会话。每个命令由 `apply` 执行，房间转移、朝向、碰撞、死亡、撤销、重置和永久宝石记账均由上游决定。
- 编码模式采用 ASCII 观察。客户端得到当前棋盘、玩家位置、房间、访问列表、相机、最近动作反馈和公开计数。历史文件、引擎摘要和调试信息留在模拟器内。审计视频根据同一棋盘绘制。
- 本卷将上游操作拆为逐次 `GameClient.step`，程序可连续发出多次请求。没有单独的序列、历史动画读取、MCP 终端或运营者热更新。与其他视觉、工具或预算轨道分开报告。
- 与上游主世界默认值一致，`max_steps` 和 `native_action_limit` 都为 `null`，引擎显式传入 `actionLimit: null`。Harbor 仍需正数时限，本卷给每局 43,200 秒（12 小时），计入服务等待。此项为本地保护时限。格式错误在服务端拒绝。未访问房间、没有出生点的房间或死亡后直接移动会返回错误，计为一次公开提交，原生动作数保持不变。死亡仍可撤销。其他引擎异常按环境故障处理。

## 评分

主指标 `gems_collected` 为原生累计宝石数。每步奖励为新增数，获得全部 100 颗才算成功。提前结束或超时保留所得宝石。验证器核对实例、初始摘要、动作统计、逐次新增的宝石和终局。探索率单列为 `100 × rooms_visited / 256`，不加到主分。

默认报告一次完整运行，与[原版榜单](https://mazebench.com/leaderboard/ai)一样区分运行条件。原编码轨道使用 ASCII，直接文本和 3D 视觉另外报告。默认 `core` 套件仍包含原来的 30 个任务。每局报告宝石数、已访问房间、探索率、原生动作数、耗时和 Harbor 的模型用量。Harbor 0.31 的输入量已含缓存，总 Token 只加输入和输出。

[预算视图](https://mazebench.com/blog?post=epoch-ai-review-response)分别以 2 亿 Token 和 2,000 美元为上限。它们仅供事后对照，不能实时限制费用。相应的总用量可用且没有超出上限时，报告该局终分。缺失用量或已经超过预算时，封存记录不足以还原刚好在该预算内的最后一次响应，对应分数记为 `null`。原始整局分数仍单独报告。本项目的客户端、计费来源和外层时限与官方环境有差异，不把成绩作为官方榜单结果。

如需复核稳定性，可另行指定 `--attempts 3`，相同配置的三个独立作业取算术平均。缺局或环境故障不出总分。两种统计均检查作业锁、任务摘要及封存证据，拒绝重复作业和跨版本混算。

## 预检、参考运行与统计

从仓库根目录安装项目和 Harbor 0.31.0。以下两条命令只做预检，不启动游戏。

```bash
harbor run --game-suite mazebench-exam --standard --list
python ci_checks/check-games.py
```

以下命令用参考程序验证跨房间收集一颗宝石、封存结果和计分。预期得 1 分，未通关。录像由公共记录器生成，保存在试局的 `artifacts/data/replay.mp4`。

```bash
harbor run --game-suite mazebench-exam --standard -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --job-name maze-reference
python game_first_exam/benchmarks/mazebench/score_exam.py jobs/maze-reference
```

## 正式运行

按[配置说明](../../../configs/harbor/README.md)准备模型凭据。以下命令会产生模型费用。每次运行使用新的作业名。

```bash
harbor run --game-suite mazebench-exam --standard \
  -c configs/harbor/codex-deepseek.json --plugin game_harbor:GameRecords \
  --job-name maze-1
```

## 正式评分

**收卷**　引擎通过管道返回每步的观测。作答结束后，模拟器可继续处理已受理的动作并封存终局。收卷命令每秒检查一次，最多等待 180 秒，检测到就绪标记后立即核对 `final.json`。命令超时上限为 210 秒。收卷不延长作答时限。若缺少终局，请核查模拟器日志和验证器记录，不能直接按零分计入成绩。

- **整卷成绩**　默认取 1 次完整探索的宝石数，每颗不同的宝石得 1 分，满分 100。提前结束或超时保留已经取得的宝石。
- **公共报告**　`gems_collected` 记录整局分数。探索率与是否集齐单独统计。评分脚本的预算视图为 `null` 时，仍可查看整局成绩。

在仓库根目录运行[评分脚本](score_exam.py)，传入同一配置、同一试卷版本的原始作业目录。当 `complete` 为 `true` 时，读取顶层的 `score_100`，结果保留两位小数。`null` 表示尚无正式成绩。

```bash
python game_first_exam/benchmarks/mazebench/score_exam.py jobs/maze-1
```

保留原作业和锁文件。另行检查稳定性时，传入三个相同配置的独立作业，`--attempts 3` 给出三局均分。该均分与默认的一局成绩分开报告。

```bash
python game_first_exam/benchmarks/mazebench/score_exam.py --attempts 3 jobs/maze-1 jobs/maze-2 jobs/maze-3
```

## 直接作答

直接文本模式沿用 ASCII 棋盘。视觉模式由上游 VisionRenderer 从原生房间状态和当前相机渲染 1024×1024 PNG，只配公开状态，不交付 ASCII、物体列表或坐标。两者保留最近五次决策，同样支持单步移动、相机、撤销、重置和访问已到过的房间。首次构建还需 npm 和 Chromium 安装源。

在仓库根目录预览，无需调用模型。正式作答沿用下方的独立验分和整卷重复次数。不同作答模式分开汇总。

```bash
for profile in codex-deepseek game-llm game-vlm; do
  harbor run --game-suite mazebench-exam --standard -l 1 \
    -c "configs/harbor/$profile.json" --show-instruction
done
```

[同题运行命令与比较边界](../../../docs/direct_play.md) · [固定控制器接口](direct_player.py)

## Harbor 0.31.0 接入

本卷 v1.2.1 的 1 个任务声明 `coding`、`direct_llm`、`direct_vlm`。脚本读取 ASCII 房间并维护跨房间地图，连续探索 43,200 秒，无另设动作总数上限。

使用受限网络。正式汇总校验准备副本和冻结源卷的摘要，按本卷规则计分。历史作业与本版分开统计。

```bash
harbor run --game-suite mazebench-exam --standard --for-agent-type coding --list
harbor run --game-suite mazebench-exam --standard -l 1 -a codex --show-instruction
```

以下回归检查不调用模型。

    python game_first_exam/tests/test_exam_binding.py
    python game_first_exam/benchmarks/mazebench/test_exam.py

### 收卷与独立验分

模拟器完成收卷后，用 episode_evidence.py 对 episode.jsonl 和 final.json 计算 SHA-256。独立验分器先核对这两份文件、冻结实例、请求编号、动作步序、累计奖励和自动结算边界，再按本游戏的规则计分。缺失或不一致的证据按基础设施错误处理。摘要用于检查可信模拟器交付过程中的完整性，无法认证被整体替换的模拟器。录像用于复查，编码失败不影响原生得分。

### 本版固定输入复测（v1.2.1）

基于 `main@a95d802a`，`python ci_checks/check-games.py` 通过。下表列出 Harbor 0.31.0 在受限网络下的样例。每局启用了资源限制，核对了监控、独立验分和录像帧数。直接作答使用固定回复代替模型请求。本轮未调用模型，样例分数仅用于复核。

| 入口 | 任务 | 步数 | 主分 | 监控样本 | 录像帧数 |
|---|---|---:|---:|---:|---:|
| `coding` | `mazebench-connected-world-i01-standard` | 98 | 1 | 6 | 99 |
| `direct_llm` | `mazebench-connected-world-i01-standard` | 5 | 0 | 3 | 6 |
| `direct_vlm` | `mazebench-connected-world-i01-standard` | 5 | 0 | 4 | 6 |

编程样例使用参考程序，收集 1 颗宝石后交卷。文本和图文样例使用相同的 5 条固定命令，分别检查 ASCII 和原生 3D 画面。

### 历史版本的固定输入复核（v1.1.3）

基于 `main@a95d802a`，`python ci_checks/check-games.py` 与 Harbor 0.31.0 的 `coding` 入口检查均通过。用固定动作或程序运行 1/1 题，未调用模型 Agent。已完成的试次均核对了资源监控记录、独立验分和录像。

执行 100 步固定路线，包含撤销和重置。单独调用 Node 原生桥接，核对房间、相机、访问记录、宝石和奖励。

| 任务 | 种子 | 过程 | 判分字段与结果 | 录像 |
|---|---:|---|---|---|
| `mazebench-connected-world-i01-standard` | 0 | 100 步，固定输入后收卷 | `gems_collected` = 1 | 实录 101 帧 |
