# Powderworld Exam v3.0.3

[标准卷](../../../configs/game_suites/powderworld-exam.toml)采用 [Powderworld 1.0.0](https://github.com/kvfrans/powderworld/tree/100770995c8f436c97a759566865e72090161bbf) 的五个测试任务生成器和 `PWEnv`。每类固定三张地图，每图独立作答三次，共 45 局。每个任务族占 20%。分档只用于本卷。

| 难度 | 题号 | 官方生成器 | 每步累计的匹配格 | 禁用元素 |
|---|---|---|---|---|
| Easy · 20% | E01–E03 | PWTaskGenPlantGasBurn | 全图空格，越早清场越好 | 无 |
| Medium · 20% | M01–M03 | PWTaskGenBuildKangarooBridge | 目标区内的袋鼠格，停留越久越好 | 袋鼠、复制器 |
| Medium · 20% | M04–M06 | PWTaskGenMakePlantSpreadWood | 全图植物格 | 植物、水、冰、复制器 |
| Hard · 20% | H01–H03 | PWTaskGenPreserveIce | 全图冰格，含新形成的冰 | 冰、复制器 |
| Hard · 20% | H04–H06 | PWTaskGenWaterMove | 容器目标区内的水格 | 水、冰、复制器 |

分档依据是地图布局和控制要求。燃烧题需要定位分散的目标。过桥题包含三种高度差，植物题从角落的小片植被开始。困难题要求在冰块融化过程中维持冰量，或把低于入口的水源引入容器。每张图使用原生生成器与禁用元素列表。

## 环境和接口

- [运行镜像](Dockerfile.runtime)和[依赖清单](requirements.txt)固定 Linux amd64、Python 3.12、CPU Torch 2.6.0、Gym 0.26.2、NumPy 1.26.4 和 scikit-image 0.24.0。源码归档 SHA-256 为 `027d02ba32239420f2e5a2397705d1afde71b00d139f59888cd7b917b7836870`。启动时再校验引擎文件和版本。无需训练库、GPU 或外部游戏资产。
- 单环境、禁用 JIT。单独保存 NumPy 和 Torch CPU 的随机数状态。仅在上游 `env` 模块内把已移除的 `np.bool` 解析到 `np.bool_`。
- `GameClient.observe()` 返回的 `observation` 含 64×64 的 `elements`、`target` 和 `weight` 矩阵，按 `[y][x]` 索引。`progress` 和 `done` 为原生常量平面的标量值。`spec()` 列出元素编号和本题的禁用编号。
- `step(action, expected_step=...)` 接收五个空格分隔的十进制整数 `element block_x block_y dx dy`。元素编号为 0–20，其他四个数为 0–7。中心是 `(8*block_x+dx, 8*block_y+dy)`。上游处理 5×5 放置、边缘裁剪和墙体。0 和禁用元素按等待处理，每步推进两个物理时刻。
- 每局限时 900 秒，不允许重置。第 200 步原生终止，适配器在向量环境重置前保存终局。提前结束或超时后，同一实例以空动作补至第 200 步，保留 `agent_steps`、`settlement_steps`、`control_end`。录像使用原生 `PWRenderer`，每秒 20 帧，位于作业的 `artifacts/data/replay.mp4`。

## 原生奖励和考试分

五个任务的目标权重均为 0 或 1。每步统计权重为 1 且元素匹配的格数。原生奖励为匹配格数除以目标区面积，实际等待时再加 0.01。燃烧、保冰和植物蔓延的面积为 4096，引水和过桥为 256。过桥的每步计数上限由初始袋鼠格数决定，模拟器启动时核对该值。原生主指标 `native_return` 保留逐步 float32 奖励之和。独立验证器根据 `target_cells`、`null_actions` 重算奖励并核对终局、补步与实例绑定。

考试只使用 200 步的累计匹配格数 S。B 是同图全等待的累计格数，R 是用合法动作在固定引擎中实测并重放确认的参考格数。参考值代表可达到的表现，不保证全局最优。每局百分制成绩为 `100 × clamp((S − B) / (R − B), 0, 1)`。这会扣除初始空格、已有植物、自然进水等被动收益，空动作奖励不参加换算。考试实例的 `success` 只标记完整结算后 S 是否大于 B。

| 题号 | 任务族 | Seed | 布局 | B | R |
|---|---|---:|---|---:|---:|
| E01 | plant-gas-burn | 167 | 大面积分区清场 | 504400 | 751710 |
| E02 | plant-gas-burn | 25 | 分离的小气团与植被 | 741600 | 767345 |
| E03 | plant-gas-burn | 314 | 贴边植被与角落气团 | 735800 | 767195 |
| M01 | build-kangaroo-bridge | 34 | 目标低 16 格 | 346 | 5033 |
| M02 | build-kangaroo-bridge | 13 | 13 个袋鼠格，目标低 32 格 | 1727 | 2086 |
| M03 | build-kangaroo-bridge | 20 | 目标高 16 格 | 0 | 4064 |
| M04 | make-plant-spread-wood | 119 | 右下角起始 56 格 | 11200 | 259489 |
| M05 | make-plant-spread-wood | 433 | 左下角起始 51 格 | 10200 | 258681 |
| M06 | make-plant-spread-wood | 71 | 左上角起始 42 格 | 8400 | 259171 |
| H01 | preserve-ice | 246 | 冰区延伸至下边缘附近 | 44226 | 141406 |
| H02 | preserve-ice | 423 | 纵向分布的冰区 | 30118 | 116579 |
| H03 | preserve-ice | 266 | 大面积冰区，外缘暴露 | 47575 | 170278 |
| H04 | water-move | 1190 | 低位水源分居两侧 | 0 | 14549 |
| H05 | water-move | 22 | 低位水源紧邻容器外壁 | 0 | 16264 |
| H06 | water-move | 1012 | 两处水源高度不同，均低于入口 | 0 | 18733 |

## 准备与运行

按[仓库说明](../../../README.md)安装 Harbor 0.31.0。从仓库根目录列出 15 个任务，此步骤不需要 Docker 或模型凭据。

```bash
harbor run --game-suite powderworld-exam --standard --list
```

首次执行前，在运行 Harbor 的 Docker 环境中构建模拟器基础镜像。构建时会下载固定提交的上游源码，其 `setup.py` 声明 MIT 许可证。

```bash
docker build --platform linux/amd64 -f game_first_exam/benchmarks/powderworld/Dockerfile.runtime -t game-tests:powderworld game_first_exam/benchmarks/powderworld
```

正式运行需要按[项目说明](../../../configs/harbor/README.md)配置 Harbor 0.31.0 和模型凭据。以下示例会产生模型调用费用。每轮使用新的作业名，三轮使用相同的模型和设置。

```bash
for n in 1 2 3
do
  harbor run --game-suite powderworld-exam --standard -c configs/harbor/codex-deepseek.json --plugin game_harbor:GameRecords --job-name "powderworld-v3-r$n" || exit 1
done
```

## 正式评分

- **整卷成绩**　15 张地图各 3 局，共 45 局。先按上式把每局累计匹配格数换算为百分制，再依次求每图、每任务族的均分。五族各占 20%，对应 Easy 20%、Medium 40%、Hard 40%。
- **公共报告**　`native_return` 包含原生等待奖励。正式成绩使用相对全等待基线的提升，不能用原生回报或成功率代替。

在仓库根目录运行[评分脚本](score_exam.py)，传入同一配置、同一试卷版本的原始作业目录。当 `complete` 为 `true` 时，读取顶层的 `score_100`，结果保留一位小数。`null` 表示尚无正式成绩。

```bash
python game_first_exam/benchmarks/powderworld/score_exam.py \
  jobs/powderworld-v3-r1 jobs/powderworld-v3-r2 jobs/powderworld-v3-r3
```

保留原始作业与锁文件，按试卷版本分别汇总。脚本核对任务摘要、模型、作业锁、验证器和封存记录。缺题、缺轮或证据不全时不出总分。

## Harbor 0.31.0 接入

本卷 v3.0.3 的 15 个任务声明 `coding`。读取元素矩阵，写入材质与位置。900 秒，停止控制后以等待补足 200 步。

使用受限网络。正式汇总校验准备副本和冻结源卷的摘要，按本卷规则计分。历史作业与本版分开统计。

```bash
harbor run --game-suite powderworld-exam --standard --for-agent-type coding --list
harbor run --game-suite powderworld-exam --standard -l 1 -a codex --show-instruction
```

以下回归检查不调用模型。

    python game_first_exam/tests/test_exam_binding.py
    python game_first_exam/benchmarks/powderworld/test_exam.py

### 收卷与独立验分

模拟器完成收卷后，用 episode_evidence.py 对 episode.jsonl 和 final.json 计算 SHA-256。独立验分器先核对这两份文件、冻结实例、请求编号、动作步序、累计奖励和自动结算边界，再按本游戏的规则计分。缺失或不一致的证据按基础设施错误处理。摘要用于检查可信模拟器交付过程中的完整性，无法认证被整体替换的模拟器。录像用于复查，编码失败不影响原生得分。

### 固定输入复核（v3.0.3）

基于 `main@a95d802a`，`python ci_checks/check-games.py` 与 Harbor 0.31.0 的 `coding` 入口检查均通过。用固定动作或程序运行 15/15 题，未调用模型 Agent。已完成的试次均核对了资源监控记录、独立验分和录像。

提交 3 次 `0 0 0 0 0`，余下 197 步交给模拟器结算。另起 PWEnv 核对原生世界、奖励和判终，末步使用环境自动重置前的奖励与结束标记。

| 任务 | 种子 | 过程 | 判分字段与结果 | 录像 |
|---|---:|---|---|---|
| `powderworld-build-kangaroo-bridge-i01-standard` | 34 | 200 步，原生终局 | `native_return` = 3.35156246 | 实录 201 帧 |
