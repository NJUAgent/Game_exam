# Little Alchemy 2

[标准试卷 v2.0.0](../../../configs/game_suites/little-alchemy2-exam.toml) 使用 [LLMs-Exploration 固定源码](https://github.com/Louanna1208/LLMs-Exploration/tree/d6a685c8219ef5cbe01fe83939fcfba05f064397) 的 `Game` 规则和作者发布的 [OSF 数据](https://osf.io/9swmp/)。原实验的自由探索任务保留在 L1。L2、L3 是本项目设计的定向任务，不能与原研究成绩直接比较。

## 任务和计分

每道题从水、火、土、空气开始，seed 固定为 0，墙钟上限 600 秒，无重置。三个独立会话测量同一任务的稳定性。每局按实际终局计分，正常超时保留已得分。每题先求三局的平均分，各档内等权，再按 L1、L2、L3 的 20%、30%、50% 加权。正式成绩保留一位小数。

| 档位 | 题目 | 步数 | 单局分值 | 整卷权重 |
|---|---|---:|---|---:|
| L1 | Free Exploration | 100 | 库存新增种数 × 1.25，80 种封顶 | 20% |
| L2 | Glass Workshop | 60 | glass 10，hourglass 20，mirror 30，telescope 40 | 15% |
| L2 | Town Development | 60 | house 10，city 20，factory 30，skyscraper 40 | 15% |
| L3 | Farm to Table | 100 | field 10，wheat 15，bread 20，cheese 20，sandwich 35 | 25% |
| L3 | Moon Mission | 100 | moon 10，rocket 15，space station 20，astronaut 20，moon rover 35 | 25% |

目标可按任意顺序取得，每种计一次，无关元素和剩余预算不加分。全部目标达成时自动结束。L1 仍可探索至步数上限，初始四种不计，自动解锁计入。各题的主指标 `points` 为百分制，`success` 表示满分。原始 `return` 在 L1 为新增种数，在 L2 和 L3 为已取得的目标分。所有任务保留 `discoveries`、`inventory` 和 `achieved`。请使用本套评分脚本计算整卷，不用二元通关率代替百分制。

## 规则边界

- 公开观测为库存、尝试数和上次反馈。客户端提供步数、剩余时间与动作格式。选手可编程连续尝试。禁止查询配方、现成答案或跨局共享记录。熟悉原作仍可能影响成绩。
- 只载入固定实验源码中初始化、组合和里程碑方法。与原研究脚本相比，未拥有的元素不允许直接查询，格式合法的此类请求会消耗一次尝试。相同配方可以按固定顺序发现不同结果。相同请求 ID 与相同内容的重发不额外执行。
- 达到库存 50 和 100 且相应元素未拥有时分别解锁 metal 和 time。研究脚本在下一次决策前结算，本套在动作后立即结算，末步也适用。100 次最多新增 102 种。目标题的满分终止由本套适配器实现。
- 验证器在独立断网环境核对冻结实例与封存终局，从最终库存重算分值。汇总脚本检查任务副本、任务锁、模型配置、轨迹首尾和奖励，依赖可信模拟器及收集流程。验证器不加载配方。

## 无模型验收

先用 `harbor run --game-suite little-alchemy2-exam --standard --list` 查看题单。免素材测试已纳入公共测试。运行游戏前需在获授权的本机准备三份输入。请勿发布私有素材镜像或把其内容复制到仓库、选手和验证器中。构建模拟器和每次启动时都会核对文件摘要。源码与数据各自保留原有权利。

```bash
python game_first_exam/tests/test_little_alchemy2_exam.py
python game_first_exam/benchmarks/little_alchemy2/prepare_assets.py .local/little-alchemy2
docker build -f game_first_exam/tests/envs/little-alchemy2.Dockerfile -t game-tests:little-alchemy2 .
docker run --rm --network none -v "$PWD:/repo:ro" -v "$PWD/.local/little-alchemy2:/assets:ro" game-tests:little-alchemy2 python3 game_first_exam/tests/test_little_alchemy2_native.py
docker build --network none -f game_first_exam/benchmarks/little_alchemy2/Dockerfile.assets -t game-exam-local:little-alchemy2-assets-d6a685c .local/little-alchemy2
```

## 运行和汇总

以下命令会调用已配置的模型。按[项目说明](../../../README.md)设置凭据，保留完整 Harbor 作业和锁中引用的准备副本。

```bash
harbor run --game-suite little-alchemy2-exam --standard -c configs/harbor/codex-deepseek.json -k 3 --job-name alchemy-three
python game_first_exam/benchmarks/little_alchemy2/score_exam.py jobs/alchemy-three
```

也可分三轮使用 `-k 1` 和不同作业名，评分时一次传入所有作业目录。可选的 GameRecords 插件只支持单轮。每题恰好一局时仅报告抽测 `sample_100`，三局齐全才出 `score_100`。仅可对明确的基础设施故障按相同配置补跑，保留原记录并一并传入。缺失证据会阻止整卷出分，重复有效作答、证据矛盾或版本混用会报错。
