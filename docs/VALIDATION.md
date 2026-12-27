# 验证流程

按[快速开始](../README.md)安装后在仓库根目录运行。完整命令以 [GitHub Actions](../.github/workflows/games.yml) 为准。下列检查无需调用付费模型。

## 静态检查与 Harbor

```bash
python ci_checks/check-games.py
python -m pip check
harbor --version
harbor run --game-suite minihack-balrog --standard --list
for name in agent_config selection parent_selection instructions harbor offline opponent wsl; do
  python "game_first_exam/tests/test_game_$name.py" || exit 1
done
python -m unittest discover -s game_first_exam/tests -p 'test_direct_*.py'
python -m unittest discover -s game_first_exam/tests -p 'test_cua_*.py'
```

静态检查覆盖套件、任务摘要、镜像、资源与隔离。Harbor 固定为 `0.31.0`。Agent 测试包含模拟调用，不证明真实模型服务可用。

```bash
# Linux Docker / WSL2. Two temporary peers on an isolated bridge, no model calls.
GAME_DOCKER_TESTS=1 python game_first_exam/tests/test_game_wsl.py -v
```

### 用 Harbor 对本地记录独立复评

只使用自己信任的本地作业。保留原作业目录、`jobs/prepared/` 下的任务副本和对应的镜像。以下命令从原作业读取已冻结的任务和环境，为 Harbor 的 `source_jobs` 派生作业生成一份新配置。使用 `regrade` 时只重跑独立 verifier，不启动 Agent、模拟器或远程对手。把 `SOURCE` 设为成功运行的作业目录。复评使用新的作业名，并保持原作业的资源执行设置。

```bash
export SOURCE=jobs/my-game-job
export RCB_LIMITS_ENFORCE=1
unset GAME_OPPONENT_DEEPSEEK_KEY
python - <<'PY'
import json
import os
from pathlib import Path

source = Path(os.environ["SOURCE"]).resolve()
config = json.loads((source / "config.json").read_text())
job = dict(schema_version=2, source_jobs=[dict(action="regrade", type="local", path=str(source))],
           tasks=config["tasks"], environment=config["environment"], retry={"max_retries": 0})
Path("jobs/regrade-config.json").write_text(json.dumps(job, indent=2))
PY
harbor run -c jobs/regrade-config.json --plugin game_network:AgentNetwork \
  --jobs-dir jobs --job-name my-game-regrade -y
```

用新试次 `config.json` 的 `source_trial.trial_id` 对齐原试次 `result.json` 的 `id`。检查 `reward_valid`、`verifier_environment_mode` 和 `exception_info`，逐次比较 `verifier/reward.json` 与 `verifier/metrics.json`。复评核验的是原始封存证据，不能用重新抽样的模型对局替代。

## 公共层和原生适配器

```bash
for name in common minigrid crafter textworld babaisai minihack; do
  docker build -f "game_first_exam/tests/envs/$name.Dockerfile" -t "game-tests:$name" . || exit 1
  docker run --rm -v "$PWD:/repo:ro" "game-tests:$name" bash game_first_exam/tests/run.sh "$name" || exit 1
done
```

## 干净检出

在新目录重新克隆、创建独立虚拟环境并安装项目。按[第一局示例](../README.md#跑通第一局)运行标准 Room 的 Oracle 和 `check-smoke-result.py`。确认成绩、采集文件、来源和录像。安装 FFmpeg 后可完整解码检查录像。

```bash
ffmpeg -v error -i jobs/room-oracle/*/artifacts/data/replay.mp4 -f null -
git status --porcelain
```

工作树应保持干净。使用缓存镜像的本地运行只能核对当前平台，首次构建和远程 CI 需另行验证。
