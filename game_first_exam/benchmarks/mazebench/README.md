# MazeBench

[原生仓库](https://github.com/mazebench/MazeBenchEngine/tree/aad6806136751cd44843dd27245bc12d83842f20) · [冻结任务](../../tasks/mazebench/mazebench-connected-world-i01-standard/) · [试卷](../../../configs/game_suites/mazebench-exam.toml)

## 范围与复现

`mazebench-exam` 1.1.0 评测连通世界的一次连续探索。起点为 HxI，地图包含 256 个房间和 100 颗宝石。每次独立启动都从同一张地图开始。实例种子 0 表示固定世界，原生引擎没有随机重建地图。

模拟器按提交号和归档 SHA-256 固定上游，以 Node.js 22.22.2 运行 `BenchmarkGameRuntime`、原生 WASM 物理引擎和 ASCII 渲染器。镜像只从上游复制运行目录和 MIT 许可，仓库不内置关卡或上游解法。首次构建需要访问 Docker 基础镜像、GitHub 和 PyPI。运行时不需要访问宿主源码或上游服务。

## 接口与差异

- Harbor 运行 coding agent。`bridge.mjs` 在模拟器私有目录中创建带完整性记录的原生会话。每个命令由 `apply` 执行，房间转移、朝向、碰撞、死亡、撤销、重置和永久宝石记账均由上游决定。
- 采用 ASCII 观察。客户端得到当前棋盘、玩家位置、房间、访问列表、相机、最近动作反馈和公开计数。历史文件、引擎摘要和调试信息留在模拟器内。审计视频根据同一棋盘绘制。
- 本卷将上游操作拆为逐次 `GameClient.step`，程序可连续发出多次请求。没有单独的序列、历史动画读取、MCP 终端或运营者热更新。与其他视觉、工具或预算轨道分开报告。
- 与上游主世界默认值一致，`max_steps` 和 `native_action_limit` 都为 `null`，引擎显式传入 `actionLimit: null`。Harbor 仍需正数时限，本卷给每局 43,200 秒（12 小时），计入服务等待。此项为本地保护时限。格式错误在服务端拒绝。未访问房间、没有出生点的房间或死亡后直接移动会返回错误，计为一次公开提交，原生动作数保持不变。死亡仍可撤销。其他引擎异常按环境故障处理。

## 评分

主指标 `gems_collected` 为原生累计宝石数。每步奖励为新增数，获得全部 100 颗才算成功。提前结束或超时保留所得宝石。验证器核对实例、初始摘要、动作统计、逐次新增的宝石和终局。探索率单列为 `100 × rooms_visited / 256`，不加到主分。

默认报告一次完整运行，与[原版榜单](https://mazebench.com/leaderboard/ai)一样区分运行条件。本卷只对应 ASCII 观测且允许编程的条件。默认 `core` 套件仍包含原来的 30 个任务。每局报告宝石数、已访问房间、探索率、原生动作数、耗时和 Harbor 的模型用量。Harbor 0.23 的输入量已含缓存，总 Token 只加输入和输出。

[预算视图](https://mazebench.com/blog?post=epoch-ai-review-response)分别以 2 亿 Token 和 2,000 美元为上限。它们仅供事后对照，不能实时限制费用。相应的总用量可用且没有超出上限时，报告该局终分。缺失用量或已经超过预算时，封存记录不足以还原刚好在该预算内的最后一次响应，对应分数记为 `null`。原始整局分数仍单独报告。本项目的客户端、计费来源和外层时限与官方环境有差异，不把成绩作为官方榜单结果。

如需复核稳定性，可另行指定 `--attempts 3`，相同配置的三个独立作业取算术平均。缺局或环境故障不出总分。两种统计均检查作业锁、任务摘要及封存证据，拒绝重复作业和跨版本混算。

## 预检、参考运行与统计

从仓库根目录安装项目和 Harbor 0.23.0。以下两条命令只做预检，不启动游戏。

```bash
harbor run --game-suite mazebench-exam --standard --list
python ci_checks/check-games.py
```

以下命令用参考程序验证跨房间收集一颗宝石、封存结果和计分。预期得 1 分，未通关。录像由公共记录器生成，保存在试局的 `artifacts/data/replay.mp4`。

```bash
harbor run --game-suite mazebench-exam --standard -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --job-name maze-reference
python game_first_exam/benchmarks/mazebench/score_exam.py jobs/maze-reference
```

如已有三个独立的同配置作业，可复核三局均值。

```bash
python game_first_exam/benchmarks/mazebench/score_exam.py --attempts 3 jobs/maze-1 jobs/maze-2 jobs/maze-3
```
