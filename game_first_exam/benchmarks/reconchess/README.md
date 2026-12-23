# Reconnaissance Blind Chess

[ReconChess 1.6.9](https://pypi.org/project/reconchess/1.6.9/) 的原生 `LocalGame` 负责侦察、走棋、吃子与终局判定。棋盘使用 `chess 1.11.2`。模拟器基于 Python 3.12 和 Debian Bookworm，Python 包的版本和下载哈希见 [requirements.txt](requirements.txt)。ReconChess 使用 BSD 3-Clause，python-chess 使用 GPL-3.0-or-later，Stockfish 使用 GPL-3.0。

## 任务与交互

目标是先吃掉对方的王。每回合先侦察，再走棋。用 `step("d4")` 查看以 d4 为中心的 3×3 区域，用 `step("e2e4")` 请求 UCI 走法。两个阶段均可 `pass`。提交与当前阶段不符的动作或不可请求的走法会消耗一次调用，棋局与阶段保持不变。

玩家只能取得公知开局、本席候选动作、侦察结果、对手吃子位置和本席上一手的请求、实际走法及吃子反馈。隐藏棋子可能让请求缩短或落空。双方均不读取对方的侦察。真实棋盘仅供裁判和录像使用。

[服务入口](serve.py) 复用公共 HTTP 接口和判分流程，在后台以 4 fps 编码 640 × 640 的原生棋盘录像。队列最多缓存 20 帧，过载时优先保留最新局面。丢帧数见 `recording.json`，结束时保存最后一帧 PNG。

## 题单与计分

[reconchess-exam](../../../configs/game_suites/reconchess-exam.toml) 的版本为 5.1.0。每档使用 4093、4241、4441 三个种子，各执黑白一次。每局独立初始化随机数生成器。单局关闭原生棋钟，限制 120 个整回合、240 次动作、900 秒。只有原生胜局得 1，其余有效结果得 0。

三档[对手](opponents.py)均使用本席反馈决策。

| 档位 | 任务标识 | 决策方式 |
|---|---|---|
| 简单 Attacker | `seek` | 从上游 `QUICK_ATTACKS` 选取独立快攻路线，黑方镜像。路线结束或受阻后，参考最近两轮侦察主动搜王。推兵失败后优先处理失子，再检查前方阻挡，仍可斜吃或改走其他棋子。 |
| 中等 Defender | `shield` | 按种子选择中心控制、出子或王翼易位开局。结合最近八轮逐渐减弱的侦察情报，评估回吃、王的安全和反击机会。 |
| 困难 Strategist | `belief` | 使用侦察和走子反馈筛选局面，最多选取 64 个加权局面参与决策，另存至多 64 个备用。比较吃王机会、丢王风险和对方回吃的可能性。 |

困难档在对局继续时排除已经吃王的假设。如果所有样本都与最新反馈冲突，就根据已知本方棋子和最近侦察修补假设，修补结果可能与较早的历史不一致。每手最多选三个符合普通国际象棋有效性检查的局面，分别向 Stockfish 15.1 请求建议，每次使用一个线程、16 MiB 哈希表和 500 个节点。引擎只参与走法排序。

## 运行

先按[仓库说明](../../../README.md)安装项目。以下命令在仓库根目录执行。运行环境为 Linux x86-64，Docker 使用 containerd 镜像存储。任务从固定摘要的 Python 基础镜像构建，安装锁定的 Python 包和 `stockfish=15.1-4`。

```bash
python scripts/prepare_games.py --suite reconchess-exam --validate-only
harbor run --game-suite reconchess-exam --standard --list
```

用空操作代理检查启动、采集和评分，不调用模型。

```bash
harbor run --game-suite reconchess-exam --standard -l 1 \
  -c configs/harbor/nop.json --plugin game_harbor:GameRecords --job-name reconchess-nop
```

按[配置说明](../../../configs/harbor/README.md)准备凭据。以下命令会产生模型费用。三轮使用相同的模型、代理和预算，每轮使用独立作业名，每题只尝试一次。

```bash
for round in 1 2 3; do
  harbor run --game-suite reconchess-exam --standard -c configs/harbor/codex-deepseek.json \
    --plugin game_harbor:GameRecords --job-name "reconchess-5.1-${round}" || exit 1
done
```

## 正式评分

- **整卷成绩**　18 题各 3 局，共 54 局。先求每题的胜率，再求每档 6 题的平均胜率，三档等权。齐卷时等价于 `100 × 总胜局数 ÷ 54`，保留一位小数。
- **公共报告**　`GameRecords` 在每轮的 `game-report/summary.json` 中记录 `success` 和胜局数 `successes`。本卷直接汇总三轮记录，单轮胜率的取值为 0 到 1。

保留原始作业与锁文件，先核对三轮的配置和预算一致。下例在仓库根目录执行，适用于上面三轮均完整的情况。若缺局、重复或有环境故障，先核查原始记录，暂不发布总分。

```bash
python - <<'PY'
import json
import tomllib
from pathlib import Path

suite = tomllib.loads(Path("configs/game_suites/reconchess-exam.toml").read_text(encoding="utf-8"))
tasks = Path("game_first_exam/tasks/reconchess")
expected = {t["name"]: (tasks / t["name"] / "DIGEST").read_text().strip() for t in suite["tasks"]}
wins, jobs, agents = 0, set(), set()
for i in (1, 2, 3):
    job = Path(f"jobs/reconchess-5.1-{i}")
    report = json.loads((job / "game-report/summary.json").read_bytes())
    group = report["benchmarks"]["reconchess"]
    actual = {name: task["digest"] for name, task in report["tasks"].items()}
    if actual != expected or not report["complete"] or group["valid"] != 18:
        raise SystemExit(f"请核对 {job} 的题单、版本和有效局数")
    jobs.add(json.loads((job / "result.json").read_bytes())["id"])
    agents.add((report["agent"], report["model"]))
    wins += group["successes"]
if len(jobs) != 3 or len(agents) != 1:
    raise SystemExit("请核对作业是否重复、模型和代理是否一致")
print(f"{100 * wins / 54:.1f}")
PY
```
