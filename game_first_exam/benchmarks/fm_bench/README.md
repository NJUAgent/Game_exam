# FM-Bench

[原生仓库](https://github.com/Analogy-AI/fm-bench/tree/47eb43922af60eebf080336ec60b029164c79e17) · [上游 Harbor Solo 口径](https://github.com/Analogy-AI/fm-bench/tree/47eb43922af60eebf080336ec60b029164c79e17/harbor_adapter) · [冻结任务](../../tasks/fm-bench/) · [试卷](../../../configs/game_suites/fm-bench-exam.toml)

## 五题设置

`fm-bench-exam` 2.2.1 每题管理一支 `mid` 俱乐部，面对 15 个脚本对手，采用等额选秀和密封报价。每题独立运行 20 个赛季，时限 43,200 秒（12 小时），最多提交 20,000 次。第一题沿用上游公开 Solo 世界，另四题是本卷定义的变体。

| 题目 | 种子 | 简单 / 中等 / 困难 | 每站查询 / 谈判 | 董事会与复活 | Oracle 原始分 | 百分制满分线 |
| --- | ---: | ---: | ---: | --- | ---: | ---: |
| [1 原版经营](../../tasks/fm-bench/fm-bench-solo-20y-i01-standard/) | 1 | 5 / 5 / 5 | 30 / 10 | 原版，3 次 | 108.5141 | 108.51 |
| [2 强敌联赛](../../tasks/fm-bench/fm-bench-elite-league-i02-standard/) | 1024 | 0 / 0 / 15 | 30 / 10 | 原版，3 次 | 98.6065 | 98.60 |
| [3 有限情报](../../tasks/fm-bench/fm-bench-limited-intel-i03-standard/) | 2026 | 5 / 5 / 5 | 8 / 4 | 原版，3 次 | 101.6787 | 101.67 |
| [4 生存挑战](../../tasks/fm-bench/fm-bench-survival-i04-standard/) | 7 | 5 / 5 / 5 | 30 / 10 | 严格，0 次 | 105.0938 | 105.09 |
| [5 极限经营](../../tasks/fm-bench/fm-bench-ultimate-i05-standard/) | 42 | 0 / 0 / 15 | 8 / 4 | 严格，0 次 | 104.7548 | 104.75 |

[场景配置](instance_schema.py)固定引擎参数和评分基准。强敌联赛和极限经营把原生 `tier_order` 全部设为 `hard`。每站查询和转会谈判单独计数，后者包括 `make_transfer_offer` 和 `respond_to_offer`。成功推进才会重置额度。

生存挑战和极限经营把目标排名的宽限从 1 降到 0，将董事会耐心固定为 2 个月。信心低于 25 进入投票区，低于 15 触发直接解雇检查。财务违规的月度信心损失从 3 增至 5。首次被解雇或进入财务接管即结算，关闭复活并设 `admin_settle_prob = 1.0`。原生引擎在这种模式下将死亡计数保持为 0，提前终局仍有时间折扣。

模拟器构建时按提交号和 SHA-256 固定上游归档，使用原生 `engine`、`score`、`params.yaml` 和规则手册，保留上游 Apache-2.0 许可及 NOTICE。只安装游戏所需的 PyYAML 6.0.3 和项目录像依赖。首次构建需要访问基础镜像、GitHub 和 PyPI。运行原生引擎不依赖上游托管服务、受限评测数据或模型密钥。

## 接口与差异

- Harbor 原生 coding agent 通过 `GameClient` 调用原版 `Game.start`、`Game.call_tool` 和 `Game.final_result`。`spec()` 提供按当前场景整理的上游手册和 26 个原生工具的参数定义。手册按实际赛制说明单级联赛、密封报价、记事本、每站额度与解雇条件。转会报价的工具说明同步采用日终结算规则。选秀、球员能力区间、转会市场、财务、董事会、赛程和执教终止均由上游管理。
- 最近决策包位于 `observation.packet`，工具响应在 `reply`。成功推进后的新包只在 `packet` 返回。终局只公开是否结束、停止点、结算原因及原始分。世界摘要、种子和事件链保留给审计。录像只画公开决策摘要。
- 本卷使用项目原有的标准字符串动作。每步一次工具调用，工具名和参数编码成单行 JSON。动作最多 3,500 个字符，整个 HTTP 请求最多 4,096 字节。无效工具、参数和超出原生预算的请求会消耗一次公开提交。服务层拒绝的格式错误不消耗提交。非有限数和绝对值超过 10¹⁰⁰ 的数值参数会被拒绝。
- 外部时间或动作耗尽、主动退出时，在当前世界的副本上调用原生 `final_result`，按 `abandoned` 计分并保留原始结算证据。只有自然终局的最后一步返回终局奖励。

## 评分

`primary_score` 保留原生 `score_v0.2` 的 `s_final`，包括负数。荣誉、实际净资产增值与阵容价值构成三个对数项，正分再乘以时间及复活折扣。`success` 表示达成 20 赛季终局。独立 verifier 检查结算类型、时长、次数、各分项与原生公式的舍入容差。

[本卷评分脚本](score_exam.py)按每题独立满分线计算 `100 × clip(s_final / 满分线, 0, 1)`。满分线沿用上游做法，取对应 Oracle 原始分向下截至两位小数。它表示该公开世界的一条可复现成绩。不同种子的原始分不能直接用来判断难度。

任务摘要、配置、封存证据与判分必须一致。脚本拒绝重复作业、同题多次记录和任务摘要不匹配的记录。

## 满分参考解

[上游 Harbor 参考资源](https://github.com/Analogy-AI/fm-bench/tree/47eb43922af60eebf080336ec60b029164c79e17/harbor_adapter/adapter/fm-bench/src/fm_bench/oracle_data)由 Analogy AI 发布。第一题原样保留上游的种子 1 动作文件和分数清单。第 2 至 5 题分别用同一提交的 [oracle_v4](https://github.com/Analogy-AI/fm-bench/blob/47eb43922af60eebf080336ec60b029164c79e17/harbor_adapter/oracle_v4.py) 默认策略生成，分别保存动作、参数、精确分数、满分线和终局摘要。上游归属和适用范围见 [NOTICE](https://github.com/Analogy-AI/fm-bench/blob/47eb43922af60eebf080336ec60b029164c79e17/NOTICE)。

每题的 `solution/` 单独封存，普通 agent 镜像、模拟器和验证器都不复制参考解。回放时先校验文件摘要，再经公开 `GameClient` 逐条检查决策站、工具响应和终局得分。评分器仅依据实际结算和题目配置判分。

生成轨迹时，上游策略可直接读取全部球员的公开能力区间、未舍入的金额以及引擎参数，不受逐站查询次数约束。其默认参数在种子 1 上调过。回放只提交引擎记录的成功动作，须遵守本题的公开接口和预算。满分不能据此解释为理论极限或模型的预期成绩。

## 运行与复现

从仓库根目录安装项目及 Harbor 0.31.0。默认 `core` 套件仍为 30 题。以下命令预检试卷，再通过参考解和空操作分别运行五题，无需模型密钥。

```bash
harbor run --game-suite fm-bench-exam --standard --list
for agent in oracle nop; do
  harbor run --game-suite fm-bench-exam --standard -c "configs/harbor/$agent.json" --plugin game_harbor:GameRecords --job-name "fm-$agent"
  python game_first_exam/benchmarks/fm_bench/score_exam.py "jobs/fm-$agent"
done
```

参考解预期五题均为 100 分，空操作预期均为 0 分。公共记录器生成的录像保存在试局的 `artifacts/data/replay.mp4`。

## 正式运行

按[配置说明](../../../configs/harbor/README.md)准备模型凭据。以下命令会产生模型费用。每次运行使用新的作业名。

```bash
harbor run --game-suite fm-bench-exam --standard \
  -c configs/harbor/codex-deepseek.json --plugin game_harbor:GameRecords \
  --job-name fm-1
```

## 正式评分

- **整卷成绩**　5 个场景各 1 次。按每题满分线将原始成绩换成百分制，再对五题等权平均，每题占 20%。
- **公共报告**　`s_final` 是原生经营分，可能为负。各题的满分线不同，请勿直接对原始分取平均。`success` 只表示完成 20 个赛季。

在仓库根目录运行[评分脚本](score_exam.py)，传入同一配置、同一试卷版本的原始作业目录。当 `complete` 为 `true` 时，读取顶层的 `score_100`，结果保留两位小数。`null` 表示尚无正式成绩。

```bash
python game_first_exam/benchmarks/fm_bench/score_exam.py jobs/fm-1
```

保留原始作业、任务副本和锁文件。按题分开运行时，同时传入同一配置的多份作业目录，每题只能出现一次。缺题或环境故障时不出总分。

## 直接作答

直接文本模型在每个决策站读取同一份手册、工具参数、决策包和本站反馈，一次回复一个工具请求。换站清空会话，持久信息依靠游戏笔记。原生调用额度、提前结算和五道题的参考分均保留。

在仓库根目录预览，无需调用模型。正式作答沿用下方的独立验分和整卷重复次数。不同作答模式分开汇总。

```bash
for profile in codex-deepseek game-llm; do
  harbor run --game-suite fm-bench-exam --standard -l 1 \
    -c "configs/harbor/$profile.json" --show-instruction
done
```

[同题运行命令与比较边界](../../../docs/direct_play.md) · [固定控制器接口](direct_player.py)

## Harbor 0.31.0 接入

本卷 v2.2.1 的 5 个任务声明 `coding`、`direct_llm`。程序调用结构化管理工具。每题最多 20,000 次、43,200 秒，目标 20 赛季，含 15 个脚本对手。

使用受限网络。正式汇总校验准备副本和冻结源卷的摘要，按本卷规则计分。历史作业与本版分开统计。

```bash
harbor run --game-suite fm-bench-exam --standard --for-agent-type coding --list
harbor run --game-suite fm-bench-exam --standard -l 1 -a codex --show-instruction
```

以下回归检查不调用模型。

    python game_first_exam/tests/test_exam_binding.py
    python game_first_exam/benchmarks/fm_bench/test_exam.py

### 收卷与独立验分

模拟器完成收卷后，用 episode_evidence.py 对 episode.jsonl 和 final.json 计算 SHA-256。独立验分器先核对这两份文件、冻结实例、请求编号、动作步序、累计奖励和自动结算边界，再按本游戏的规则计分。缺失或不一致的证据按基础设施错误处理。摘要用于检查可信模拟器交付过程中的完整性，无法认证被整体替换的模拟器。录像用于复查，编码失败不影响原生得分。

### 本版固定输入复测（v2.2.1）

基于 `main@a95d802a`，`python ci_checks/check-games.py` 通过。下表列出 Harbor 0.31.0 在受限网络下的样例。每局启用了资源限制，核对了监控、独立验分和录像帧数。直接作答使用固定回复代替模型请求。本轮未调用模型，样例分数仅用于复核。

| 入口 | 任务 | 步数 | 主分 | 监控样本 | 录像帧数 |
|---|---|---:|---:|---:|---:|
| `coding` | `fm-bench-limited-intel-i03-standard` | 1 | 0 | 3 | 2 |
| `direct_llm` | `fm-bench-solo-20y-i01-standard` | 2 | 0 | 3 | 3 |

编程样例提交一次选秀指令，直接文本样例提交两次工具请求。两局均主动结束，只验证接口和收卷，不能据此评价完整 20 个赛季的策略。

### 历史版本的固定输入复核（v2.1.3）

基于 `main@a95d802a`，`python ci_checks/check-games.py` 与 Harbor 0.31.0 的 `coding` 入口检查均通过。用固定动作或程序运行 5/5 题，未调用模型 Agent。已完成的试次均核对了资源监控记录、独立验分和录像。

重放本题的参考指令，完成 20 个赛季。5 份程序共 27,963 次调用，独立引擎重放的期末世界指纹、事件链与分数均已核对。表中的 `s_final` 为归一化前的原生分。

| 任务 | 种子 | 过程 | 判分字段与结果 | 录像 |
|---|---:|---|---|---|
| `fm-bench-elite-league-i02-standard` | 1024 | 5977 步，原生终局 | `s_final` = 98.6065 | 实录 5978 帧 |

本地有 5 题出现监控采样时间戳回拨，按记录顺序核对了样本数和容器配额。
