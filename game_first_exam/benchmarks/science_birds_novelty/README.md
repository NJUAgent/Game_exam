# Science Birds Novelty Exam v1.2.7

[标准试卷](../../../configs/game_suites/science-birds-novelty-exam.toml)从 Science Birds Novelty α0.6.6 的 competition 关卡中选取三张地图。每局在独立进程中完成一关，目标是消灭关卡中的所有猪。试卷评测根据画面规划投射的能力，不覆盖完整的 novelty 检测赛程。

| 难度 | 任务标识 | 关卡组 | 类型 | 地图 | 可用小鸟 |
|---|---|---:|---|---|---:|
| Easy | `easy-i01` | 37 | type70 | `00318` | 1 |
| Medium | `medium-i02` | 36 | type30 | `00153` | 1 |
| Hard | `hard-i03` | 38 | type80 | `00101` | 2 |

## 操作与时限

每局作答 **600 秒**，最多接受 **8 条指令**，不能重开。作答时间包括思考、工具调用和等待游戏响应的时间。小鸟用完或提前获胜时，游戏可以在指令上限前结束。

通过 `GameClient` 读取 640 × 480 的原生截图和当前状态，按 `x y tap_ms` 的格式提交三个整数。坐标为拉回小鸟后的释放点，原点在截图左上角。第三个数为释放后触发技能的延迟毫秒数，0 表示不触发。坐标超出画面时，格式正确的指令会消耗一步，但不会发射。`shots` 统计已接受的指令数。详见[操作说明](../../tasks/science-birds-novelty/science-birds-novelty-easy-i01-standard/instruction.md)。

## 判终与计分

投射后，Unity 的胜负状态可能晚于积分更新。适配器在 `PLAYING` 时最多等待 2 秒复查，读到 `WON` 或 `LOST` 就停止。复查计入作答时限，不消耗额外动作。仍在进行的关卡可继续操作。

验证器核对终局状态、原生关卡分 `native_level_score` 和指令数。获胜得 100 分。其余有效结果按 `min(40, native_level_score / 250)` 计分，超时按已封存的进度结算。

轨迹和终局写入作业的 `artifacts/data/episode.jsonl` 和 `final.json`。回放 `replay.mp4` 保留初始画面和各步结果，`replay.last.png` 保留终帧。回放时长不代表模型思考时间。

## 本地准备

按[仓库说明](../../../README.md)安装 Python 3.12 和 Harbor 0.31.0。从仓库根目录列出三项任务，无需调用模型。

```bash
harbor run --game-suite science-birds-novelty-exam --standard --list
```

从[上游固定版本](https://gitlab.com/aibirds/sciencebirdsframework/-/tree/1bc38e50bdcfd2eef4b3ecbd5ef693995486c075)准备 `ScienceBirds/linux.zip` 的完整 Git LFS 文件和 `src/client/agent_client.py`。将两个文件放在仓库外同一目录的根层，将 `science_upstream` 指向该目录。原生游戏和客户端遵循[上游许可](https://gitlab.com/aibirds/sciencebirdsframework/-/tree/1bc38e50bdcfd2eef4b3ecbd5ef693995486c075/License)。

```bash
docker build --platform linux/amd64 --build-context "science_upstream=$science_upstream" \
  -t game-exam-science-birds-novelty:1bc38e50-rgb-ws game_first_exam/benchmarks/science_birds_novelty
```

[Dockerfile](Dockerfile)校验两份输入的 SHA-256，并编译 [ExamServer.java](ExamServer.java)。它启动原生 Java GPI，将容器内 GPI 与 Unity 的 WebSocket 连接丢失检查周期设为 600 秒。作答时限由各任务的 `task.toml` 独立指定。Xvfb 和 Mesa 提供软件渲染。Java 端口开始监听时 Unity 可能仍在载入。赛题首次握手可使用 90 秒启动预算中的剩余时间，完成后恢复每次通信 30 秒的超时设置。该调整不改变发射动作、物理推进、判终或计分。遇到空白画面时，适配器会重试，连续 12 次空白按环境故障处理。

[适配器](adapter.py)把发布包默认配置的首关路径替换成当前题目的路径，保留原始关卡文件。`BASE_LEVEL` 标识该默认路径，恰好与 Medium 相同。试卷仅使用 `easy`、`medium` 和 `hard` 三个实例标识。

## 正式运行

按[配置说明](../../../configs/harbor/README.md)准备模型凭据。以下命令会产生模型费用。三轮使用同一配置，各用独立作业名。

```bash
for round in 1 2 3; do
  harbor run --game-suite science-birds-novelty-exam --standard \
    -c configs/harbor/codex-deepseek.json --plugin game_harbor:GameRecords \
    --job-name "science-birds-novelty-r$round" || exit 1
done
```

## 正式评分

**收卷**　发射后需要依次读取游戏状态、积分和截图。作答结束后，模拟器可继续处理已受理的动作并封存终局。收卷命令每秒检查一次，最多等待 180 秒，检测到就绪标记后立即核对 `final.json`。命令超时上限为 210 秒。收卷不延长作答时限。若缺少终局，请核查模拟器日志和验证器记录，不能直接按零分计入成绩。

- **整卷成绩**　Easy、Medium、Hard 各 1 张地图，每图 3 局，共 9 局。按胜负和原生关卡分逐局换算为百分制，先取每图均分，再对三图等权平均。
- **公共报告**　`native_level_score` 是原生关卡积分。换算时还需查看胜负，不能先平均原生积分再折算。`shots` 统计已接受的指令，实际发射须结合轨迹和画面核实。

在仓库根目录运行[评分脚本](score_exam.py)，传入同一配置、同一试卷版本的原始作业目录。当 `complete` 为 `true` 时，读取顶层的 `score_100`，结果保留一位小数。`null` 表示尚无正式成绩。

```bash
python game_first_exam/benchmarks/science_birds_novelty/score_exam.py \
  jobs/science-birds-novelty-r1 jobs/science-birds-novelty-r2 jobs/science-birds-novelty-r3
```

保留三轮的原始作业、锁文件和任务副本。只汇总同一模型、同一版任务的作业。缺少有效成绩时查看 `missing`。

## Harbor 0.31.0 接入

本卷 v1.2.7 的 3 个任务声明 `coding`。程序读取原生竞赛视图后构造射击文本。600 秒、最多 8 条，需区分无效格式和坐标越界。 画面由程序读取，动作是游戏专用文本指令，当前未绑定直接视觉或桌面控制入口。

使用受限网络。正式汇总校验准备副本和冻结源卷的摘要，按本卷规则计分。历史作业与本版分开统计。

```bash
harbor run --game-suite science-birds-novelty-exam --standard --for-agent-type coding --list
harbor run --game-suite science-birds-novelty-exam --standard -l 1 -a codex --show-instruction
```

以下回归检查不调用模型。

    python game_first_exam/tests/test_exam_binding.py
    python game_first_exam/benchmarks/science_birds_novelty/test_exam.py

### 收卷与独立验分

模拟器完成收卷后，用 episode_evidence.py 对 episode.jsonl 和 final.json 计算 SHA-256。独立验分器先核对这两份文件、冻结实例、请求编号、动作步序、累计奖励和自动结算边界，再按本游戏的规则计分。缺失或不一致的证据按基础设施错误处理。摘要用于检查可信模拟器交付过程中的完整性，无法认证被整体替换的模拟器。录像用于复查，编码失败不影响原生得分。

### 固定输入复核（v1.2.7）

基于 `main@a95d802a`，`python ci_checks/check-games.py` 与 Harbor 0.31.0 的 `coding` 入口检查均通过。用固定动作或程序运行 3/3 题，未调用模型 Agent。已完成的试次均核对了资源监控记录、独立验分和录像。

使用原生 GPI 发射一次 `160 300 0`。3 题独立运行的初始和动作后状态指纹、奖励及判终一致。Unity 实时动画导致简单关初始截图与困难关发射后截图的跨次哈希有差异。同次客户端末帧与无损图像一致。

| 任务 | 种子 | 过程 | 判分字段与结果 | 录像 |
|---|---:|---|---|---|
| `science-birds-novelty-easy-i01-standard` | 0 | 1 步，原生终局 | `native_level_score` = 0 | 实录 2 帧 |

本地有 1 题出现监控采样时间戳回拨，按记录顺序核对了样本数和容器配额。
