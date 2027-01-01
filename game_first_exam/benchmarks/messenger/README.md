# MESSENGER

[标准考试](../../../configs/game_suites/messenger-exam.toml) · [任务与预算](../../tasks/messenger/messenger-program-i01-standard/README.md) · [题面](../../tasks/messenger/messenger-program-i01-standard/instruction.md)

`messenger-exam` v1.4.3 包含一道编程题。提交一个 Python 控制器，在 60 局原生 Stage Three 游戏中根据手册找出真信件并送到真正的收件人。

环境绑定到 [MESSENGER `8b1b767`](https://github.com/ahjwang/messenger-emma/tree/8b1b767e01cc23cb7b2cb6c184cde2d8c6b7b49a) 和作者的 [PyVGDL fork `fd1198c`](https://github.com/ahjwang/py-vgdl/tree/fd1198c93efd27cb465c7f0b05e07a6e9cda8cea)，提交和 URL 见 [SOURCE.json](SOURCE.json)。前者使用 MIT，后者的许可见其 `LICENSE.txt`。测试环境从固定提交获取原版地图、手册、规则与渲染资产。[考试镜像](Dockerfile.runtime) 使用 Python 3.10、Gym 0.23.1、NumPy 1.23.5 和 Pygame 2.6.1。

## 考试流程

每次独立作答限时 1,500 秒。每份程序运行三组各 20 局，每局最多 28 步，第 28 步送达仍计分。每次决策限 0.1 CPU 秒。

| 分组 | 主动逃离的对象 | 追击者数量 |
|---|---|---:|
| M1 | 真收件人 | 1 |
| M2 | 真信件 | 1 |
| M3 | 真信件 | 2 |

每局都有敌人、假信件和假收件人。追击者只统计这三者中移动类型为 `Chaser` 的角色。每组额外的假描述各有 10 局指向信件、10 局指向收件人。程序看不到组别。

实例的 `schedule.offsets` 记录各组相对于实例种子的偏移量。按种子升序从原生测试集选取符合移动类型和描述配额的对局，各组内的移动变体均衡抽取。入选局均已用原生引擎重放一条 28 步内的送达路线。路线不随试卷分发。实例指纹绑定种子列表、步数和环境版本。

每局启动一个新的 Python 进程。网格包含 `entities`（10×10×5）和 `avatar`（10×10×1），实体层每步打乱。`act(obs, manual)` 每步收到新网格和本局同一个手册列表，执行器在调用前恢复列表内容。状态可以保存在模块内，回调应将输入视为只读。`python /app/submit.py <文件>` 每档选一个公开验证关卡，分别检查至多三个连续动作，均通过才替换交卷文件。该工具只检查接口，不检查 CPU 用时。也可直接交卷。

答题与执行器镜像使用 [公开 SDK](public_sdk.py)，只保留训练和验证数据以及这些环境所需的规则和地图。完整测试材料只供模拟器和验证器使用。答题阶段保留模型所需的公开网络，禁止另行获取、重建或打包测试数据，需结合运行记录审核。离线执行时不允许访问网络。

每组得分为 `100 × (取信率 + 2 × 送达率) / 3`，三组等权。只有最后保存的常规文件 `/app/output/solution.py` 参与评分。缺交记零分。每组的 `missing_submission` 和 `episodes_with_actions` 分别记录缺交标记和执行过动作的局数。收集失败、程序摘要不一致或局数不完整会使成绩无效。完整试卷包含三次独立作答，各轮同权。

- Harbor 结束答题后，由主容器通过 GameClient 确认服务就绪，再单向交付程序。模拟器使用独立的接收目录，答题容器无法挂载它。交卷时没有隐藏测试反馈。
- 模拟器只在收集信号到达后启动判分。外部不能请求推进隐藏对局。标准服务的一步对应一局自动测评。控制器仍按每个原生 tick 观察和行动。60 步与 1,500 秒编程预算分别统计。
- 执行器以只读方式读取程序，每局启动一个低权限进程。它只通过已经建立的 Unix socket 接收观测并返回动作。离线阶段采用 Linux seccomp，控制器及其子进程不能创建网络套接字。需要运行镜像内的 libseccomp，若策略加载失败，考试停止。
- 独立验证器校验封存记录和实例绑定，按逐局证据重算分组成绩。每局用同一局种子初始化 Python、NumPy 和重置后的 VGDL 移动随机源。录像重放逐步检查原生奖励，并核对终局与观测轨迹摘要。

## 从仓库根目录运行

按仓库说明安装 Harbor 0.31.0。首次执行需要用 Docker BuildKit 构建 Python 3.10 环境。构建会从上游获取固定提交。

```bash
python ci_checks/check-games.py
harbor run --game-suite messenger-exam --standard --list

rev=8b1b767e01cc23cb7b2cb6c184cde2d8c6b7b49a
docker build --build-context "upstream=https://github.com/ahjwang/messenger-emma.git#$rev" \
  -t "game-exam-messenger:$rev" -f game_first_exam/benchmarks/messenger/Dockerfile.runtime game_first_exam/benchmarks/messenger

harbor run --game-suite messenger-exam --standard -c configs/harbor/oracle.json \
  --plugin game_harbor:GameRecords --job-name messenger-oracle
```

内置 oracle 使用固定动作，适合检查收卷、60 局运行和验证器。它不代表模型水平。原始逐局记录在 trial 的 `artifacts/evidence/results.jsonl`，分组得分在 `verifier/reward.json`。视频在验证阶段生成，路径为 `verifier/replay.mp4`。

## 三轮模型作答

按[配置说明](../../../configs/harbor/README.md)准备凭据。以下命令会产生模型费用。三轮使用同一配置，各用新的作业名。

```bash
for round in 1 2 3; do
  harbor run --game-suite messenger-exam --standard -c configs/harbor/codex-deepseek.json \
    --plugin game_harbor:GameRecords --job-name "messenger-r$round" || exit 1
done
```

## 正式评分

- **整卷成绩**　每份控制器运行 M1、M2、M3 各 20 局。三组等权得到单份成绩，再对 3 份独立答卷取平均，共 180 局。
- **公共报告**　`exam_score` 已包含该份程序的取信、送达和三组权重。单轮报告只覆盖一份程序。

在仓库根目录运行[评分脚本](score_exam.py)，传入同一配置、同一试卷版本的原始作业目录。当 `complete` 为 `true` 时，读取顶层的 `score_100`，结果保留一位小数。`null` 表示尚无正式成绩。

```bash
python game_first_exam/benchmarks/messenger/score_exam.py \
  jobs/messenger-r1 jobs/messenger-r2 jobs/messenger-r3
```

请保留三轮的原始作业、任务副本与锁文件。只汇总相同任务摘要和 agent 配置的独立作答。缺轮时查看 `missing`。

## Harbor 0.31.0 接入

本卷 v1.4.3 的 1 个任务声明 `coding`。1,500 秒写 Python 的 act(obs, manual)。模型交一次文件，回调读网格与手册。公共 60 步表示 60 场，每场最多 28 次决策。 使用独立程序执行器。截止后主容器停止，GameDockerEnvironment 通过公共封存目录检查取出单个常规文件。模拟器计算文件摘要，执行器只读封存副本。开发容器与模拟器不共享可写目录，收卷无需外网。

使用受限网络。正式汇总校验准备副本和冻结源卷的摘要，按本卷规则计分。历史作业与本版分开统计。

```bash
harbor run --game-suite messenger-exam --standard --for-agent-type coding --list
harbor run --game-suite messenger-exam --standard -l 1 -a codex --show-instruction
```

以下回归检查不调用模型。

    python game_first_exam/tests/test_exam_binding.py
    python game_first_exam/benchmarks/messenger/test_exam.py

### 收卷与独立验分

模拟器完成收卷后，用 episode_evidence.py 对 episode.jsonl 和 final.json 计算 SHA-256。独立验分器先核对这两份文件、冻结实例、请求编号、动作步序、累计奖励和自动结算边界，再按本游戏的规则计分。缺失或不一致的证据按基础设施错误处理。摘要用于检查可信模拟器交付过程中的完整性，无法认证被整体替换的模拟器。录像用于复查，编码失败不影响原生得分。

v1.4.3 的客户端镜像从 HTTPS Debian 镜像源获取软件包，下载失败时最多重试 4 次。游戏引擎、题面、正式计分和赛程沿用 v1.4.2。

### 本版固定输入复测（v1.4.3）

基于 `main@a95d802a`，`python ci_checks/check-games.py` 通过。下表列出 Harbor 0.31.0 在受限网络下的样例。每局启用了资源限制，核对了监控、独立验分和录像帧数。本轮未调用模型，样例分数仅用于复核。

| 入口 | 任务 | 步数 | 主分 | 监控样本 | 录像帧数 |
|---|---|---:|---:|---:|---:|
| `coding` | `messenger-program-i01-standard` | 60 | 2.77778 | 3 | 1205 |

本次使用内置参考程序。60 场合成一次提交的主分，完整榜仍需要规定的重复次数。

### 历史固定输入复核（v1.4.2）

基于 `main@a95d802a`，`python ci_checks/check-games.py` 与 Harbor 0.31.0 的 `coding` 入口检查均通过。用固定动作或程序运行 1/1 题，未调用模型 Agent。已完成的试次均核对了资源监控记录、独立验分和录像。

提交仓库的示例控制器。对照 60 局的 785 个原生动作、逐步奖励、对局状态链与分数。

| 任务 | 种子 | 过程 | 判分字段与结果 | 录像 |
|---|---:|---|---|---|
| `messenger-program-i01-standard` | 75001 | 60 局，原生终局 | `exam_score` = 2.77777778 | 验分回放 1205 帧 |
