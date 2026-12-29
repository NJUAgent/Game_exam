# Game Exam

Game Exam 用 [Harbor](https://github.com/laude-institute/harbor) 运行游戏评测。选择任务与 Agent 后，Harbor 启动容器、执行任务并收集结果。游戏保留原生环境和评分，公共框架负责题面分发、资源限制、记录核对和汇总。

当前发布范围为 **8 个 Benchmark、12 个套件、53 道去重任务**。套件可以重叠，任务数包含不同的关卡、种子和运行设置。

| Benchmark | 任务数 | 评测内容 |
| --- | ---: | --- |
| MiniGrid | 18 | 网格导航、钥匙与门、动态障碍 |
| Crafter | 4 | 生存与制作，包含 1 道实时任务 |
| TextWorld | 9 | 文字冒险、收集与烹饪 |
| Baba Is AI | 2 | 移动文字块改变规则 |
| MiniHack | 11 | 房间导航、迷宫与解谜，包含 1 道特权任务 |
| [Breakout](game_first_exam/benchmarks/breakout/README.md) | 3 | 控制挡板、击砖 |
| [Q*bert](game_first_exam/benchmarks/qbert/README.md) | 3 | 跳跃、改变方块颜色与避敌 |
| [Seaquest](game_first_exam/benchmarks/seaquest/README.md) | 3 | 潜艇操控、氧气管理与救援 |

[ALE 套件](game_first_exam/benchmarks/ale/README.md)合并以上三个 Atari 游戏，分别汇总。每题在 20 分钟内最多提交三个独立运行的控制器，以最高核验分计分（0–100）。例如 `harbor run --game-suite ale --standard --family volley --list`。

## 跑通第一局

准备 Python 3.12、Git、Docker 和 Compose v2。建议使用支持按摘要加载本地镜像的 containerd 镜像存储。首次构建需要联网。以下命令在仓库根目录运行，使用参考程序 Oracle，无需模型密钥。

```bash
git clone https://github.com/NJUAgent/Game_exam.git
cd Game_exam
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
harbor --version
harbor run --game-suite minihack --standard --family room --list
```

确认版本为 `0.31.0`，列表应只显示 `minihack-room-i01-standard`。启动这一局并核对结果。

```bash
harbor run --game-suite minihack --standard --family room \
  -c configs/harbor/oracle.json --plugin game_harbor:GameRecords \
  --jobs-dir jobs --job-name room-oracle -y
python ci_checks/check-smoke-result.py jobs/room-oracle
```

预期参考程序用 **4 步拿到 100 分**。重新运行请换一个作业名。报告在 `jobs/room-oracle/game-report/REPORT.md`，本局录像在试次目录的 `artifacts/data/replay.mp4`。保留整个作业目录和 `jobs/prepared/`，便于复核。

## 换任务或 Agent

```bash
# 查看全部标准任务
harbor run --all --standard --list

# 查看 Room 分发给文本 Agent 的说明，不调用模型
harbor run --game-suite minihack --standard --family room \
  -c configs/harbor/direct-llm.json --show-instruction

# 列出特权和实时任务
harbor run --game-suite minihack --privileged --list
harbor run --game-suite crafter --realtime --list
```

- **执行方式**由任务声明。标准任务通过受限接口操作游戏。特权 Room 允许本地检查环境并提交动作序列。实时 Crafter 会在接受首个计划后持续推进。不同条件分开报告。
- **Agent** 通过 Harbor 选择。可将 Oracle 配置换成 [DeepSeek Harness、Codex 或 Claude Code 等配置](configs/harbor/README.md)。真实模型需要提供相应凭据，可能产生费用。直接文本 Agent 已绑定标准 Room。视觉和屏幕操作接口提供开发模板，本版没有对应的可运行题目。
- **网络与资源**默认使用受限网络。镜像在首局前准备，游戏服务和评分器全程离线。Agent 执行时可访问必要的内部服务和至多一个获准的模型 API 主机。设置 `RCB_LIMITS_ENFORCE=1` 启用额外资源限制。实际生效情况以试次记录为准。详见[运行与隔离](docs/protocol/running.md)。

## 开发与验证

[公共架构与接入流程](docs/game_framework.md) · [任务说明模板](docs/templates/game-standard/README.md) · [套件清单](configs/game_suites/) · [本地验证](docs/VALIDATION.md)

```bash
python ci_checks/check-games.py
python game_first_exam/tests/test_game_harbor.py
```

本项目沿用 [Embodied First Exam](https://github.com/mll-lab-nu/embodied-first-exam) 的任务组织和评测流程。框架使用 [MIT 许可证](LICENSE)，上游环境及依赖的来源见 [UPSTREAM.md](UPSTREAM.md)。
