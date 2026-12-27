# Selenia City

环境使用 [CodinGame 官方裁判 d1cc8a1](https://github.com/CodinGame/FallChallenge2024-SeleniaCity/tree/d1cc8a14b1f43692f5ce52c17946ef9039d4cb0e)、CodinGame SDK 4.5.0 和 Java 17。上游赛事仓库未附通用许可证，构建[裁判镜像](Dockerfile.runtime)时从固定提交获取源码及资源。

## 环境与指标

- 每个 `step` 提交一行当月原生指令，可用分号连接。公开观测包含月份和原生输入行，依次为资金、路网、舱车和新增建筑。
- Java 探针从固定的原生格式地图重放已提交的命令，在下一月的决策点停止。下个月输入和已完成月份积分来自原生裁判。每次重放复用 SDK 的指令判定、运输模拟和结束规则。重放指令在 SDK 内按原版时限提交，Agent 墙钟与游戏内的月份分别计数。调整大图或长局前应测量重放成本。
- 每步奖励为原生累计运输分的增量。主指标为官方运输分，成功使用官方裁判胜负。命令格式错误可能导致提前结束。资金不足、管道交叉等无法执行的建设指令由原生裁判忽略。可信 JSONL 保留每月指令和积分变化。
- 观测字段和操作语法详见 [官方规则](https://raw.githubusercontent.com/CodinGame/FallChallenge2024-SeleniaCity/d1cc8a14b1f43692f5ce52c17946ef9039d4cb0e/config/statement_en.html)。

## 标准模式考试

[selenia-city-exam](../../../configs/game_suites/selenia-city-exam.toml) v5.0.4 包含 13 张不同的地图，每图独立作答一次。每局 900 秒，共 20 个月，每月提交一行指令。考生仅能看到当月可用资金、已有交通网和当月新增的建筑。

- 基础分流占 20%。在同类模块之间分配客流，应对通勤方向与抵达批次的变化。
- 动态扩张占 40%。新增停机坪、目的地和分批客流会改变运力需求。管道和传送门建成后会保留到终局。
- 多段换乘占 40%。每个停机坪有 8 到 15 类目的地。跨区客流共用站点和管道，部分城区在后半局开放。

单图百分制得分为 `100 × min(1, 原生累计运输分 / 参考分)`。组内等权平均后按上述权重相加，整卷总分保留一位小数。官方裁判的胜负和超过参考分的原生积分单独保留。作答超时时，按已完成月份的有效记录计分。

| 组别 | 地图 | 任务 | 满分所需原生积分 |
|---|---|---|---:|
| balance | `test3.json` | 均衡分流 | 244,440 |
| balance | `C1-B.json` | 双城通勤 | 373,484 |
| balance | `C1-C.json` | 分批到站 | 454,181 |
| expansion | `C2-A.json` | 环形扩建 | 487,172 |
| expansion | `C2-B.json` | 两岸开发 | 551,149 |
| expansion | `C2-C.json` | 轮班换区 | 495,836 |
| expansion | `C2-D.json` | 集中到港 | 476,544 |
| expansion | `C2-E.json` | 五区分流 | 445,664 |
| transfer | `C3-A.json` | 共用站点 | 480,112 |
| transfer | `C3-B.json` | 双向交叉 | 476,837 |
| transfer | `C3-C.json` | 中央大道 | 418,268 |
| transfer | `C3-D.json` | 远近分流 | 432,702 |
| transfer | `C3-E.json` | 两次扩城 | 476,566 |

第一题使用官方地图 `test3.json`。官方示例 `test1.json` 仅供引擎回归，不在题单内。其余 12 张地图按原生格式编写，每图由模拟器与回放验证器分别装入，地图摘要和参考分保存在 [instance_schema.py](instance_schema.py)。所有停机坪的目标类型在启用时均有对应模块，新建筑不会落在先前建筑之间可能建成的管道上。

新图的参考分来自可复现的完整运输方案。制题时逐月读取已公开的建筑和资金，比较新建线路、重排舱车和扩容对当月运输的影响，再交由固定版本的 Java 裁判执行全部 20 个月。参考分代表一条可达路线，不要求考生使用相同方案。

## 准备与运行

按[项目说明](../../../README.md)安装 Python 3.12 和 Harbor 0.31.0。从仓库根目录列出 13 题，此步骤无需 Docker 或模型凭据。

```bash
harbor run --game-suite selenia-city-exam --standard --list
```

首次运行或切换裁判版本时，先在运行 Harbor 的 Docker 环境构建本地镜像。模拟器和验证器都使用此标签。

```bash
docker build -f game_first_exam/benchmarks/selenia_city/Dockerfile.runtime -t game-tests:selenia-city .
```

按 [Harbor 配置说明](../../../configs/harbor/README.md) 设置凭据。以下命令会调用模型，每次执行请使用新的作业名。

```bash
harbor run --game-suite selenia-city-exam --standard -c configs/harbor/codex-deepseek.json --plugin game_harbor:GameRecords --job-name selenia-city-r1
```

## 正式评分

**收卷**　Java 裁判的单次重放限时 30 秒。作答结束后，模拟器可继续处理已受理的动作并封存终局。收卷命令每秒检查一次，最多等待 60 秒，检测到就绪标记后立即核对 `final.json`。命令超时上限为 90 秒。收卷不延长作答时限。若缺少终局，请核查模拟器日志和验证器记录，不能直接按零分计入成绩。

- **整卷成绩**　13 张地图各 1 局。按上表参考分换算为百分制后，分别求三组均分。基础分流占 20%，动态扩张占 40%，多段换乘占 40%。
- **公共报告**　`native_score` 是原生运输积分。不同地图的参考分不同，直接平均原始积分不能得到整卷分。

在仓库根目录运行[评分脚本](score_exam.py)，传入同一配置、同一试卷版本的原始作业目录。当 `complete` 为 `true` 时，读取顶层的 `score_100`，结果保留一位小数。`null` 表示尚无正式成绩。

```bash
python game_first_exam/benchmarks/selenia_city/score_exam.py jobs/selenia-city-r1
```

保留原始作业目录、锁文件和终局记录。分批运行时只合并相同 agent 和模型配置下互不重叠的题目。缺题或证据不完整时不出总分，重复作答、任务版本不符或评分记录冲突时会报错。

每局的 `artifacts/data/replay.mp4` 记录实况面板。验证器完成评分后，用原生裁判重放指令，核对积分、完成月份和终局判定，再用官方视图渲染 `verifier/replay.mp4`。原生回放依赖 Linux x86-64 版 esbuild 和 Chromium。回放不可用时可查阅 `verifier/recording.json` 和实况录像，评分保持不变。

## Harbor 0.31.0 接入

本卷 v5.0.4 的 13 个任务声明 `coding`。按月读取文本，拼装多条建设命令。900 秒、20 个月。

使用受限网络。正式汇总校验准备副本和冻结源卷的摘要，按本卷规则计分。历史作业与本版分开统计。

```bash
harbor run --game-suite selenia-city-exam --standard --for-agent-type coding --list
harbor run --game-suite selenia-city-exam --standard -l 1 -a codex --show-instruction
```

以下回归检查不调用模型。

    python game_first_exam/tests/test_exam_binding.py
    python game_first_exam/benchmarks/selenia_city/test_exam.py

### 收卷与独立验分

模拟器完成收卷后，用 episode_evidence.py 对 episode.jsonl 和 final.json 计算 SHA-256。独立验分器先核对这两份文件、冻结实例、请求编号、动作步序、累计奖励和自动结算边界，再按本游戏的规则计分。缺失或不一致的证据按基础设施错误处理。摘要用于检查可信模拟器交付过程中的完整性，无法认证被整体替换的模拟器。录像用于复查，编码失败不影响原生得分。

### 固定输入复核（v5.0.4）

基于 `main@a95d802a`，`python ci_checks/check-games.py` 与 Harbor 0.31.0 的 `coding` 入口检查均通过。用固定动作或程序运行 13/13 题，未调用模型 Agent。已完成的试次均核对了资源监控记录、独立验分和录像。

连续 20 个月提交 `WAIT`。将逐月结果与同一地图上一次性重放全部指令的 Java 原生裁判比对。

| 任务 | 种子 | 过程 | 判分字段与结果 | 录像 |
|---|---:|---|---|---|
| `selenia-city-balance-i01-standard` | 0 | 20 步，原生终局 | `native_score` = 0 | 实录 21 帧、验分回放 362 帧 |

本地有 3 题出现监控采样时间戳回拨，按记录顺序核对了样本数和容器配额。
