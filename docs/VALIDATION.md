# 验证流程

按[快速开始](../README.md)安装后在仓库根目录运行。完整命令以 [GitHub Actions](../.github/workflows/games.yml) 为准。下列检查无需调用付费模型。

## 静态检查与 Harbor

```bash
python ci_checks/check-games.py
python -m pip check
harbor --version
harbor run --game-suite minihack-balrog --standard --list
for name in agent_config selection parent_selection instructions harbor offline; do
  python "game_first_exam/tests/test_game_$name.py" || exit 1
done
python -m unittest discover -s game_first_exam/tests -p 'test_direct_*.py'
python -m unittest discover -s game_first_exam/tests -p 'test_cua_*.py'
```

静态检查覆盖套件、任务摘要、镜像、资源与隔离。Harbor 固定为 `0.31.0`。Agent 测试包含模拟调用，不证明真实模型服务可用。

## 公共层和原生适配器

```bash
for name in common minigrid crafter textworld babaisai minihack fightingice; do
  docker build -f "game_first_exam/tests/envs/$name.Dockerfile" -t "game-tests:$name" . || exit 1
  docker run --rm -v "$PWD:/repo:ro" "game-tests:$name" bash game_first_exam/tests/run.sh "$name" || exit 1
done
```

FightingICE 的矩阵检查覆盖编程任务装配、协议、封存、原生证据校验和排名。使用官方 ZIP 的 [Arena Oracle 验收](../game_first_exam/benchmarks/fightingice/arena.md#validation) 另行运行，包含 Harbor、监控、陪练与双向正式赛。

## 干净检出

在新目录重新克隆、创建独立虚拟环境并安装项目。按[第一局示例](../README.md#跑通第一局)运行标准 Room 的 Oracle 和 `check-smoke-result.py`。确认成绩、采集文件、来源和录像。安装 FFmpeg 后可完整解码检查录像。

```bash
ffmpeg -v error -i jobs/room-oracle/*/artifacts/data/replay.mp4 -f null -
git status --porcelain
```

工作树应保持干净。使用缓存镜像的本地运行只能核对当前平台，首次构建和远程 CI 需另行验证。
