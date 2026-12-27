# CodinGame 套件与评分

CodinGame 共有 15 款游戏和 16 个配置项。Ants 在单 Agent 和双 Agent 套件中分别评估固定对手和独立提交之间的胜负。所有配置使用同一套原生交互协议，先练习，再提交一份 Python 策略。每名作者独立使用 600 秒。

| 套件 | 待测 Agent | 配置项 |
| --- | ---: | --- |
| codingame-one | 1 | Selenia City、Bender Episode 4、Ants 对 Harvest、BlockOut、Minesweeper |
| codingame-two | 2 | Ants、Seabed Security、SnakeByte、Legends of Code & Magic、Potion Brewing、Ocean of Code |
| codingame-three | 3 | Olymbits、Mad Knights、Poker、Code à la Mode、Mean Max |

## 正式赛

- 单人题使用至少 20 个彼此独立、与公开练习不同的留出用例。BlockOut 和 Minesweeper 按原生通关计分。Selenia City 按每图的原生点数除以事先验证的参考点数，上限为 1，失败或回合超时得零。Bender 通关后按每图参考程序长度除以实际程序长度，上限为 1，未通关得零。四题分别对各自的用例等权平均。
- 单 Agent Ants 使用 ants-fixed-v1 的 strong 档 Harvest。Growth 是同池的 stronger 档，可供另做难度对照。正式赛前固定独立种子，至少 10 个种子，每个种子换边打两场。固定对手原生被淘汰时，先保留裁判证据再核查该局。参见 [固定对手校准](opponents/ants/CALIBRATION.md)。
- 双 Agent 至少用 10 个独立种子，每个种子跑完两种座次。三 Agent 至少用 4 个独立种子，每个种子跑完六种座次。每局对每名对手按胜 1、平 0.5、负 0 计分，再取平均。Code à la Mode 每种搭档组合玩一轮，各席位以自己参与的两轮总分排名。
- 每名 Agent 先在座次和种子上平均，再对同一配置内的不同游戏等权。三个套件分别报告。不同推理档位使用独立作者试次，其成绩说明本场参赛策略的表现。

## 最终评分

`scripts/report_codingame_scores.py` 按套件汇总 0–100 分。单 Agent 用五题的等权均值做同条件排行。双 Agent 和三 Agent 分别报告胜负积分和可用的分差积分。每款参与分差统计的游戏事先登记与裁判版本绑定的尺度 S。原生分差为 Δ 时，积分为 `50 + 50 × Δ / (S + abs(Δ))`。只对原生分值可比较且所有座次有效的种子计算分差，同时记录覆盖范围。只表示原生名次、淘汰或判罚的结果保留胜负积分。完整场次的原始记录继续保留在竞技场产物中。

## 验分凭据

更新后先重新生成任务环境。每个席位在启动策略时将实际源码摘要写入 `launched-*`。整组对局结束后，宿主写入 `evidence.json`，将名单、用例或种子、目标值、座次、策略摘要和原生记录逐局关联。凭据和赛程由评测方保管。回放路径相对于该组比赛的根目录。

汇总器按赛程读取各局 `game.json`，重算原生分、超时、名次、胜者和积分，核对 `results.json`、`summary.json` 和冻结文件。缺局、重复、替换或冲突会终止汇总。缺少整项游戏时仅报告已有分项，套件胜负分和分差分均为空。旧格式缺少凭据，需沿用冻结策略与赛程重新运行竞技场。

## 执行与回放

三套试卷均为 2.0.0。通过 `scripts/prepare_codingame_suite.py --render` 生成 16 份冻结任务。每题只声明 `coding`，因为作者需要提交完整程序。练习进程从标准输入接收本席信息，向标准输出写入动作。回放只供赛后检查。使用 Harbor 0.31.0 的 restricted 模式，每个席位单独启动一个试次。Harbor 先采集作者输出并停止作者容器，再依次封存监控记录和练习凭据。独立验分容器核对源码、练习收据和原生回放。Harbor 的 0 或 1 分仅表示交付情况。

`scripts/run_codingame_arena.py --require-cutoff` 从每个试次的 `artifacts/app/output/bot.py` 读取源码，复核题目、独立验分结果、资源采样、练习回放、策略摘要和截止时间。作者开始到停止后收据封存超过 600 秒时拒绝入赛。BlockOut 与 Minesweeper 通过重复的 `--case` 传入私有用例，Selenia City 与 Bender 用 `--solo-schedule` 传入带摘要与逐图目标的私有清单。正式策略运行在无网络、只读根文件系统的独立席位，席位间只通过原生裁判交互。裁判与席位建议绑定不同物理核。

正式赛保留原生回合时限，外层裁判墙钟限制为 180 秒。如需复测，使用相同冻结源码、裁判版本和完整赛程另建输出目录，保留原记录并注明采用的批次。直接替换单局文件会导致凭据不匹配。`--viewer` 为 SDK 游戏导出回放。Mean Max 保留原生回合数据，可由操作者生成离线回放。

## 原生包

上游提交锁定在 `exams.json`。用 `prepare_native.py` 构建基础原生包。用 `extend_native.py --base "$NATIVE_NINE" --sources "$SOURCES" --output "$NATIVE_EXPANDED" --java-home "$JAVA_HOME" --maven "$MAVEN"` 构建 15 题扩展包。扩展构建使用 Java 17 和 Maven 3.9.9。原版检出位于 `sources/<exam>`，Mean Max 兼容参考位于 `sources/meanmax-compat`。原生包、私有用例和评测产物保存在仓库外。

Minesweeper 每局由私有种子驱动，保留首点击安全检查和原有重采样，公开练习种子为 0。Potion Brewing 的编译补丁仅显式指定 Java 泛型。Mean Max 保留官方游戏逻辑，兼容层负责旧协议和原生数据导出。
