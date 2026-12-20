# TowerMind

[试卷 v1.3.0](../../../configs/game_suites/towermind-exam.toml) 共五个原版关卡。每关用 101、203、307、409、503 五个固定种子，各独立运行一次，共 25 局。第 4、5 关每局允许决策 3,600 秒，第 6–8 关为 2,400 秒。每局不可重置，无额外动作步数上限。完整试卷的决策预算合计 20 小时，自动结算、容器准备和验证另计。

## 任务与重复测量

Agent 编程操作[原生玩家界面](../../tasks/towermind/towermind-level-4-i01-standard/instruction.md)。公开观测只有当前的 512 × 512 RGB 画面。每条合法指令给出两维坐标和一个 0–11 的动作类型。读取画面不会推进游戏。

每关的五局用于观察独立会话的稳定性。种子写入原版配置，也参与实例指纹计算。对相同动作序列的本地跨种子回放中，同关的五局呈现相同的画面和生命变化。不同的指纹不能证明有不同的地图。汇总时请注明五关、每关五次。

## 结算与成绩

- 每局从 20 点基地生命开始。自然终局剩余生命乘 5 就是正式单局分数，最高 100 分。失守为 0 分。剩余至少 1 点生命算胜利。
- 提前结束控制或用尽时间时，原 Unity 进程继续执行等待动作，直到自然终局。原生中断或证据不完整时不给成绩。不能按接管时的生命提前得分。
- 五局取平均得到关卡分，五关各占 20%。只有 25 局全部有效时才给出 `score_100`，结果保留一位小数。每关仅取种子 101 的五局抽测只给出 `sample_100`。
- 验证器、Harbor 公共报告和[整卷评分脚本](score_exam.py)都使用 `exam_score` 作为主指标。原生累计奖励、到达的波次、游戏秒数、动作有效率、接管生命和自动等待步数仅供分析。原生动作统计排除等待。模拟器的 `control_end` 记录收到的停止信号，外层作业的 `harbor_timeout` 单独统计。二者可以不同。
- [隔离验证器](exam_metrics.py)核对实例摘要、终局、决策反馈、动作顺序、状态指纹、奖励和接管前后的轨迹。汇总时还核对准备好的任务、作业锁、执行配置、模型和奖励文件。验证依赖容器隔离与可信收集流程，不在评分机上重跑 Unity。

v1.3.0 更新任务说明、录像依赖和成绩证据格式，保留原关卡、种子、时限和按生命计分的规则。旧版作业只能用原版本复核。离线复现已有动作不代表重新调用模型。

## 环境与验证

The adapter uses the upstream Unity Linux x86-64 player and both official TowerMind wrappers. `SOURCE.json` pins the archive and wrapper source by commit and SHA256. The simulator extracts a private copy and applies the level and seed selected for the run, following the upstream LLM example. The level seed is passed through the game configuration. The separate ML-Agents initialization seed uses the official Python example's default. All other game settings come from the pinned archive.

Initialization resets through the TowerMind wrappers after the Gym bridge discovers its agent slots. The bridge uses the reported sensor names to route the player camera and JSON texture to the official observation wrapper. The first reset observation starts the public episode. The adapter records the first native terminal or interrupted transition and closes the episode.

The public `player-rgb-v1` profile exposes one cached 512×512 RGB player frame as PNG. Actions carry two coordinates in `[-3, 3]` and a native integer action type from 0 through 11 as a string, for example `"-1.5 1.2 2"`. The official wrapper handles native action mapping. The JSON state, raw step metadata, configuration, seed and fingerprints stay inside the simulator. The fingerprint covers the cached RGB pixels, JSON observation, instance identity and step outcomes.

The development instance reports cumulative native reward as its primary metric. It stores the native-invalid and total action counts from the JSON feedback, using the upstream example's criteria and excluding no-ops. The shared runtime's Boolean outcome records native termination with the base alive, using health directly from the native observation.

The Python ML-Agents gRPC listener binds to the simulator's own IPv4 loopback. The network test uses independent sim and client images, an internal Docker network and no shared mounts. Its client only carries the shared HTTP client, the connection helper and the probe. Keep those boundaries when packaging a Harbor task. Upstream static assets are public independently of access to the live simulator.

The files-only image carries implementation and dependency inputs. The test image downloads and verifies the original assets at build time. It uses the upstream Colab example's Xvfb screen settings and lets Unity select its graphics backend. The image includes Mesa's software OpenGL and Vulkan drivers. When starting the official Linux player, the adapter disables the two Mesa anisotropic texture-filter extensions for that process. In the tested llvmpipe environment, the default filtering corrupts the byte values in the JSON sensor at reset. This renderer setting also applies to the player camera. The sensor and its stock decoder are used directly. The simulator loads the Gym bridge from the installed ML-Agents distribution directly because the package's Gym registry initializer attempts a remote manifest fetch. The Linux regression runs the stock wrappers with the upstream LLM launch sequence first, then compares adapter rewards and termination on the same action sequence. The host registers the native schema in `configs/game_benchmarks.toml`. The development instance in `game_first_exam/tests/fixtures/towermind-instance.json` exercises the integration independently of the exam tasks.

The [exam tasks](../../tasks/towermind/) pin the initial state fingerprints, including the camera image, for all 25 level and seed combinations. Both the simulator and verifier receive these fingerprints.

Run from the repository root on a Linux Docker host.

```bash
docker build -f game_first_exam/tests/envs/towermind.Dockerfile -t game-tests:towermind .
docker run --rm --init --network none -v "$PWD:/repo:ro" game-tests:towermind bash -ec 'python3 game_first_exam/tests/test_towermind_contract.py && xvfb-run -a -s "-screen 0 1400x900x24" python3 game_first_exam/tests/test_towermind_native.py'
docker build --target client -f game_first_exam/tests/envs/towermind.Dockerfile -t game-tests:towermind-client .
bash game_first_exam/tests/check-towermind-network.sh
```

## 运行与汇总

使用 Python 3.12 和 Harbor 0.23.0。在仓库根目录执行以下检查，无需请求模型。

```bash
python game_first_exam/tests/test_towermind_exam.py
harbor run --game-suite towermind-exam --standard --list
```

原生对照、网络测试与下列等待基线使用本机 Docker。等待基线用于检查游戏终止、证据收集和计分，不提供通关解法。

```bash
harbor run --game-suite towermind-exam --standard -l 1 -c configs/harbor/oracle.json --job-name tower-wait
```

按 [Harbor 配置说明](../../../configs/harbor/README.md) 准备模型配置。下方第一条命令会产生模型费用。保留原始作业和锁文件引用的任务目录。

```bash
harbor run --game-suite towermind-exam --standard -c configs/harbor/codex-deepseek.json --plugin game_harbor:GameRecords --job-name tower-full
python game_first_exam/benchmarks/towermind/score_exam.py jobs/tower-full
```

遇到确认的基础设施故障时，使用相同配置只补测受影响的任务，汇总时同时传入原作业与补测目录。有效的零分和超时结算均占用作答机会。重复有效成绩、混用版本或证据相互矛盾时拒绝汇总。缺失证据的作答列入 `unresolved`，不能靠补跑覆盖。
