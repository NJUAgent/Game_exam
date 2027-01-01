# Collab-Overcooked

[正式试卷 v5.1.1](../../../configs/game_suites/collab-overcooked-exam.toml) · [冻结任务](../../tasks/collab-overcooked/) · [固定版本的原生厨房](https://github.com/YusaeMeow/Collab-Overcooked/tree/d7ae1aa5e63d8ec076e96ee437fcbbd095278ef4)

两席分别控制主厨和助手，协作完成一道菜。只有主厨拿到完整菜谱。每道菜两局均从同一初始布局开始。

## 题目与截止时间

| 原生等级 | 菜名 | 原生订单 | 按时交付的最后一步 | 作答秒数 |
| --- | --- | --- | ---: | ---: |
| L5 | 西兰花泥菜豆饼 | `mashed_broccoli_and_bean_patty` | 83 | 2260 |
| L5 | 胡萝卜泥鹰嘴豆饼 | `mashed_carrot_and_chickpea_patty` | 83 | 2260 |
| L5 | 花椰菜泥小扁豆饼 | `mashed_cauliflower_and_lentil_patty` | 83 | 2260 |
| L5 | 土豆泥豌豆饼 | `mashed_potato_and_pea_patty` | 83 | 2260 |
| L5 | 红薯泥菜豆饼 | `mashed_sweet_potato_and_bean_patty` | 83 | 2260 |
| L6 | 土豆胡萝卜洋葱饼 | `potato_carrot_and_onion_patty` | 97 | 2540 |
| L6 | 罗马生菜豌豆番茄饼 | `romaine_lettuce_pea_and_tomato_patty` | 97 | 2540 |
| L6 | 红薯菠菜蘑菇饼 | `sweet_potato_spinach_and_mushroom_patty` | 97 | 2540 |
| L6 | 芋头菜豆甜椒饼 | `taro_bean_and_bell_pepper_patty` | 97 | 2540 |
| L6 | 西葫芦青豌豆洋葱饼 | `zucchini_green_pea_and_onion_patty` | 97 | 2540 |

试卷覆盖原生 L5、L6 的全部十道菜。每级五道菜的协作流程相近，主要变化是食材组合。L6 需要额外处理和交接第三种食材。布局为 `new_env`，种子为 0，每局最多执行 120 个联合动作，交付即结束。表中的步数从 1 开始，包含最后一步。原生时间戳从 0 开始。令 D 为原生参考步数乘以 1.5 后向下取整，则最后可按时交付的联合步为 D + 1。作答预算为 600 + 20 × (D + 1) 秒。

两席准备好后共用倒计时。决策次数、联合步数与墙钟分别计量。公开对话可能消耗多次决策和墙钟时间。提前收卷只计已执行的联合动作。零步、缺失封存证据或验证失败不产生有效成绩。

## 计分和兼容性

- 单局主分 `exam_score = 70 × SR + 30 × PC`。实时 `delivered` 表示原生厨房交付。`SR` 与 `on_time` 表示按时交付，决定正式成功标记。迟交是有效局，`late=1`，保留部分分。未按时交付时，原生 `time_step.py` 只保留时间戳严格小于 D 的动作。
- PC 是两席分别与原生参考动作序列匹配后所得分数的平均值。原生 `Evaluation.evaluate` 保留各席最佳参考匹配。`IC` 和 `RC` 分别反映发起和回应协作的表现，仅供诊断。仅凭总分无法推断对话质量。
- 固定上游版本在 `overcooked_mdp.py` 的烤箱分支中会将装盘记录覆盖成放入食材。模拟器仅在主厨从持空盘变为持已装盘的目标菜，且原生动作被记成烤箱放入时记录证据。L5、L6 的验证器只在原生截断后仍有该动作时，对内存副本修正对应标签并重算 PC。实际动作、奖励、时限和封存日志保持原样。
- `native_PC` 和 `native_exam_score` 保留修正前的匹配度和相同权重下的原始分数。`metrics.json` 中 `oven_corrections` 列出修正时间戳，`reward.json` 中同名数值表示次数。原生详细报告为 `evaluation_result.json`，发生修正时另存 `adjusted/evaluation_result.json`。比较不同批次的成绩时，需使用相同的题单、限时和等级权重。

## 离线检查与环境准备

按仓库说明安装 Harbor 0.31.0。以下检查不调用模型。

```bash
kitchen=game_first_exam/benchmarks/collab_overcooked
python "$kitchen/run_pair.py" configs/harbor/codex-deepseek.json --job-name kitchen-list --list
```

首次运行前，在 Linux 上用 Docker BuildKit 构建四个基础镜像。

```bash
python game_first_exam/benchmarks/collab_overcooked/engine.py
```

镜像标签包含上游提交号和本地 `Dockerfile`、`requirements.txt` 的联合摘要。构建文件或依赖清单变化时重新执行上述命令。玩家客户端、相似度服务和评分脚本均从任务固定的文件镜像加载。

## 双席运行

启动器将同一份 Codex 配置绑定至两席，保留模型和工具选项。两席的程序在独立容器中运行，各自只有自己的角色通道和上下文。Harbor 管理网络，角色进程禁用监听和 IP 数据报，保留出站 TCP 和各自的 Unix socket。模拟器通过本地 Unix 通道交互。原生目录名 `gpt-4o` 与截断脚本使用的 `DeepSeek-V3` 仅为兼容路径，实际模型见 Harbor 锁和结果。

主容器负责协调。受限模式启动前会拒绝单席配置，分别在两席镜像离线核对 Codex 版本。两席各自的限额为 1 CPU、1 GiB 内存和 128 个进程与线程。双席入口会核对两席资源并在发送角色题面时显示对应的限额。共享计时和角色信息由厨房服务提供。

**真实模型和对话相似度请求都会产生 API 费用。** 按配置提供模型凭据，另设 `COLLAB_API_KEY` 供相似度服务使用，可用 `COLLAB_EMBEDDING_BASE_URL` 选择兼容端点。受限模式要求 Codex 与上游 embedding 使用同一获准的 HTTPS 主机，配置中 extra_allowed_hosts 仅列该主机。默认嵌入地址是 api.openai.com。仅有文本模型接口的配置可列题，不能跑原生对话相似度。服务在独立容器中从标准输入接收密钥，每次只比较两句对话。连接或响应等待超过 30 秒按服务故障中止，不能用这类故障替代模型失败。

先令 KITCHEN_CODEX_PROFILE 指向符合上述条件的 Harbor Codex 配置。三项调用服务与协调容器共用 Harbor 的受限出站策略，角色文件系统各自隔离。厨房仍只连接本局隔离网络，独立验分容器全程无网。

一次启动默认运行十道菜各一局。下面的 Bash 示例会运行 2 轮，共 20 局。请为每次正式考试选择新的作业名前缀，保留原始记录。

```bash
set -e
kitchen=game_first_exam/benchmarks/collab_overcooked
for round in {01..02}; do
  python "$kitchen/run_pair.py" "$KITCHEN_CODEX_PROFILE" --job-name "kitchen-$round"
done
```

## 正式评分

- **整卷成绩**　10 道菜各 2 局，共 20 局。先求每道菜的均分，再对同级的 5 道菜取平均。L5 占 40%（每题 8%），L6 占 60%（每题 12%）。
- **公共报告**　`exam_score` 使用按时交付和校正后的动作匹配分。`native_exam_score` 保留校正前的数值。单轮均分和等级等权均分都不包含整卷权重。

在仓库根目录运行[评分脚本](score_exam.py)，传入同一配置、同一试卷版本的原始作业目录。当 `complete` 为 `true` 时，读取顶层的 `score_100`，结果保留一位小数。`null` 表示尚无正式成绩。

```bash
python game_first_exam/benchmarks/collab_overcooked/score_exam.py jobs/kitchen-01 jobs/kitchen-02
```

## 完整性与补跑

`per_level` 列出等级权重和均分，未收齐的等级均分为 `null`。`per_task` 和 `per_level` 中的 `weight_percent` 均表示占整卷的百分比。

汇总器核对任务摘要、模型配置、计时倍率、作业与单局身份、原生轨迹哈希、实时终局、验证器指标和 Harbor 结果。它信任隔离模拟器与验证器的记录，不重新运行游戏。同一作业每题最多一局，同一局不能重复使用。`per_task` 逐题给出有效局、无效局、平均分、原生分、按时率、迟交率、未交付率、超时次数和协作指标。

`voids` 列出框架认定的基础设施无效局。`pending` 表示锁中仍缺单局结果，`missing` 按菜列出距 2 局还缺几局。证据冲突会报错，需先核查原记录。正常模型超时保留有效进度，不能换掉低分局。

补跑时用 `run_pair.py` 的 `-i` 只选择作废题，使用相同配置和新作业名。将补跑作业目录追加到原 2 轮之后。额外的有效局按同一题的作废顺序填补名额，`replacements` 记录对应的单局 ID。超过每题 2 局有效作答会报错。

## 直接作答

将 `configs/harbor/game-llm.json` 交给 `run_pair.py`。两席分别运行固定控制器，只读取自己的角色指令、当前消息和最近三次对话，返回计划和可选发言。两席均能看到 v5.0.4 补充的烤箱装盘计分规则。共享时钟、相似度服务、动作提交和独立验分与 Codex 共用。角色模型凭据和 `COLLAB_API_KEY` 分开提供。

在仓库根目录预览，无需调用模型。正式作答沿用下方的独立验分和整卷重复次数。不同作答模式分开汇总。

```bash
python game_first_exam/benchmarks/collab_overcooked/run_pair.py \
  configs/harbor/game-llm.json --job-name kitchen-text-preview --list
```

[同题运行命令与比较边界](../../../docs/direct_play.md) · [固定控制器接口](direct_player.py)

## Harbor 0.31.0 接入

本卷 v5.1.1 的 10 个任务声明 `coding`、`direct_llm`。脚本驱动两名角色的独立观测、同步动作和对话。需要专用双角色入口，普通单会话预览不能替代。每局最多 120 个联合动作，墙钟 2,260 或 2,540 秒。

使用受限网络。正式汇总校验准备副本和冻结源卷的摘要，按本卷规则计分。历史作业与本版分开统计。

```bash
harbor run --game-suite collab-overcooked-exam --standard --for-agent-type coding --list
harbor run --game-suite collab-overcooked-exam --standard -l 1 -a codex --show-instruction
```

以下回归检查不调用模型。

    python game_first_exam/tests/test_exam_binding.py
    python game_first_exam/benchmarks/collab_overcooked/test_exam.py

### 收卷与独立验分

模拟器完成收卷后，用 episode_evidence.py 对 episode.jsonl 和 final.json 计算 SHA-256。独立验分器先核对这两份文件、冻结实例、请求编号、动作步序、累计奖励和自动结算边界，再按本游戏的规则计分。缺失或不一致的证据按基础设施错误处理。摘要用于检查可信模拟器交付过程中的完整性，无法认证被整体替换的模拟器。录像用于复查，编码失败不影响原生得分。

v5.0.4 在十道题的评分段补充了烤箱装盘的 PC 匹配规则和 `native_PC` 对照字段。原生动作、验分逻辑和截止时间均沿用 v5.0.3。该次修改仅复核分发题面和非模型回归。

### 本版固定输入复测（v5.1.1）

基于 `main@a95d802a`，`python ci_checks/check-games.py` 通过。下表列出 Harbor 0.31.0 在受限网络下的样例。每局启用了资源限制，核对了监控、独立验分和录像帧数。直接作答使用固定回复代替模型请求。本轮未调用模型，样例分数仅用于复核。

| 入口 | 任务 | 步数 | 主分 | 监控样本 | 录像帧数 |
|---|---|---:|---:|---:|---:|
| `coding` | `collab-overcooked-mashed-broccoli-and-bean-patty-i01-standard` | 120 | 0 | 5 | 121 |
| `direct_llm` | `collab-overcooked-sweet-potato-spinach-and-mushroom-patty-i01-standard` | 120 | 0 | 9 | 121 |

两名角色在独立会话中提交固定动作，步数为厨房联合动作数。10 题的两种题面均核对了烤箱装盘匹配和 `native_PC` 的区别。

### 历史版本的固定输入复核（v5.0.3）

基于 `main@a95d802a`，`python ci_checks/check-games.py` 与 Harbor 0.31.0 的 `coding` 入口检查均通过。用固定动作或程序运行 10/10 题，未调用模型 Agent。已完成的试次均核对了资源监控记录、独立验分和录像。

两个席位各提交 6 次 `wait(1)`。将双通道输入与原生厨房日志的订单、时间戳、动作和得分逐步比对。本例未调用语义服务。

| 任务 | 种子 | 过程 | 判分字段与结果 | 录像 |
|---|---:|---|---|---|
| `collab-overcooked-mashed-broccoli-and-bean-patty-i01-standard` | 0 | 6 步，固定输入后收卷 | `exam_score` = 0 | 实录 7 帧 |

本地有 1 题出现监控采样时间戳回拨，按记录顺序核对了样本数和容器配额。
