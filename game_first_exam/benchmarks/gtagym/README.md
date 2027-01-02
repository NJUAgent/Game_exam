# GTAGym / GTAVBench

环境绑定到 [GTAGym `0d8f0fd`](https://github.com/ljbro/GTAGym/tree/0d8f0fd7396caa4ccbbab9fe50ab382db717f773)。这是作者发布的 GTAVBench，可运行 Babylon.js / GTA_SZ 重建场景和作者发布的图像环境。题目 ID 从上游冻结 catalog 读取。交互和自动判定由上游执行。游戏代码及各类资产的版权与许可分别记录于上游 `ACKNOWLEDGEMENTS.md` 和 `licenses/`。

## 独立试卷

[gtagym-exam 1.2.1](../../../configs/game_suites/gtagym-exam.toml) 从原始 150 题中选取 60 题。完整任务名为 `gtagym-<原题 ID>-standard`。每题一个冻结实例，运行一次。新增试卷不改变 Game Exam 默认 `core` 套件的 30 道题。

| 原分组 | family | 原题编号 n | 题数 | 每题提交上限 |
|---|---|---|---:|---:|
| C01 | outdoor-road | 04、05、06、10、17、18 | 6 | 300 |
| C03 | follow | 01、06 | 2 | 300 |
| C04 | chase | 01–13 | 13 | 300 |
| C05 | escape | 01–16 | 16 | 300 |
| C08 | air | 01–08 | 8 | 300 |
| C10 | shooting | 01、12、19 | 3 | 20 |
| C11 | sniper | 02、03、04、05、07、09、10、12、17、18、21、22 | 12 | 20 |

- 每题 10,800 秒，单局，无重置。原生任务还可能有自己的模拟时间限制。编码模式的英文题面只显示在 1280 × 720 首帧。3D 场景和图像题都使用上游的私有浏览器会话、步进时钟、低画质、单轮至多 1 秒和 `gui-actions-v7`。
- 3D 题的种子等于 1234 加上游 `selectFullTasks` 返回的完整序列中的零基下标。图像题固定为 1234。启动时检查真实任务 ID、种子、原始英文指令、原生初始标记、零时刻、画幅和输入状态。每轮另记录包含原生角色、任务进度和输入的状态摘要。渲染耗时和墙钟时间不参与比较。
- 同一批次固定使用 GPU 或 CPU。私有模拟时间录像取样为 1 fps。物理步长仍是 1/60 秒，公共回放由项目记录器按动作保存。首次加载完整城市可能耗时数分钟。主容器和资源监控都等待模拟器健康检查通过后启动。建议单机串行，每个模拟器预留 10 CPU、6 GiB 内存。GPU 版 `c03-n06` 的模拟器需要 12 GiB 内存，见下方资源回归。公共录像使用原项目的 `game-files-0.7.3` 记录器，输出 `replay.mp4`。
- 模拟器启动后通过私有管道调用上游 `GameSession`。客户端仅收到截图、动作接受标记和原生结果。语义无效的提交消耗一次公共额度，原生时钟与状态保持不变。网络重试沿用项目请求 ID 去重。只有模拟器访问游戏、标注和原生轨迹。独立判分容器使用冻结实例与可信终局。
- 环境故障或无效测次不计有效题。保留原始任务副本和作业。评分脚本复核 Harbor 锁文件、任务摘要、agent 配置与每份终局。重复题、跨版本、混合渲染后端或混合 agent 会报错。
- 图像题提供由固定场景标注离线生成的鼠标动作，经原生 GUI 转换和 `replayStatic` 复核。运行时参考解只用公共客户端。45 道 3D 题的 `oracle = "none"`，随题参考脚本只提交一次短等待检查通路。冻结元数据记录的是随题脚本的覆盖范围。后续离线通关样例见下文。

## 渲染器选择

在 Linux 或 WSL2 上从仓库根目录执行。下面的命令只运行一道图像题的本地参考解。删除 `-i gtagym-c10-n01-standard` 可选择全部 60 题。评测自己的 agent 时，在 `--` 后传入对应的 Harbor 配置。

```bash
python game_first_exam/benchmarks/gtagym/run_exam.py --renderer auto -i gtagym-c10-n01-standard -- -c configs/harbor/oracle.json --plugin game_harbor:GameRecords
```

- `auto` 为默认模式。每批在启动 Harbor 前，用同一原生镜像启动一次无外网的上游浏览器，验证 1280 × 720 WebGL2 绘制及像素读回。确认 NVIDIA 硬件渲染后整批使用 GPU。设备不可用或图形预检失败时整批使用 Chromium SwiftShader。预检不加载城市、不启动 agent，不消耗作答时间和尝试次数。每局仍由上游在实际城市场景中核验渲染器。
- `gpu` 要求预检通过，否则停止。`cpu` 跳过 GPU 预检。原有的 `harbor run --game-suite gtagym-exam --standard` 仍使用仓库中固定的 CPU 任务。`--list` 只列出任务，`--prepare-only` 可在不启动 agent 的情况下预检并生成 Harbor 配置。
- GPU 模式需要 Docker 的 NVIDIA 设备透传和可用的硬件 WebGL。只有 `sim` 申请一张卡，按项目资源表格式记录 8 GiB 显存预算。标准模式的资源监控只对 `main` 执行限制，模拟器显存是观察项。受限模式下 WSL2 不挂载宿主图形库，auto 在开考前选用 CPU，强制 GPU 会明确报错。其他 WSL2 GPU 环境还需 Mesa D3D12，启动器只向模拟器只读挂载所需的图形库。原生 Linux 无需 WSL 挂载。
- 启动器在 `jobs/prepared` 保留本批次任务、配置和 `*.renderer.json`。GPU 副本的模拟器与判分器实例、资源声明及任务摘要一起生成。原任务目录不变。实际设备名写入私有终局的 `metrics.renderer_name`，客户端仍只看到原有截图、动作接受标记和结果。开考后发现渲染不符即按环境故障处理，不切换后端或重试。
- 使用 `score_exam.py` 分开报告 CPU、原生 NVIDIA 和 WSL GPU 结果。它从本地冻结任务重建对应的 Harbor 摘要并复核终局，不依赖启动器的记录文件。不同渲染器的像素可能略有差异。

## 本地检查

从仓库根目录执行。依赖项目固定的 Harbor 0.31.0、Docker 和共享文件镜像。模拟器构建从固定提交取得源码并校验归档与目录摘要。仓库不打包游戏资源。使用支持本地 OCI 摘要引用的 Docker 存储。

```bash
python scripts/files_image.py build gtagym-files
python scripts/files_image.py verify-image gtagym-files
python -S ci_checks/check-games.py
harbor run --game-suite gtagym-exam --standard --list
python game_first_exam/benchmarks/gtagym/run_exam.py --prepare-only -i gtagym-c10-n01-standard
```

以下命令通过标准 CPU 路径验证一道射击题。单题能得到任务分数，整卷总分需集齐 60 道题。

```bash
harbor run --game-suite gtagym-exam --standard -i gtagym-c10-n01-standard -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --job-name gtagym-probe
python game_first_exam/benchmarks/gtagym/score_exam.py jobs/gtagym-probe
```

## 正式运行

按[配置说明](../../../configs/harbor/README.md)准备凭据。以下命令会调用模型完成 60 题，可能产生较高费用。使用新的作业名，保留本批的任务副本和原始作业。

```bash
python game_first_exam/benchmarks/gtagym/run_exam.py --renderer auto -- \
  -c configs/harbor/codex-deepseek.json --plugin game_harbor:GameRecords --job-name gtagym-full
```

## 正式评分

**收卷**　浏览器单步响应的初始等待上限为 300 秒。作答结束后，模拟器可继续处理已受理的动作并封存终局。收卷命令每秒检查一次，最多等待 360 秒，检测到就绪标记后立即核对 `final.json`。命令超时上限为 390 秒。收卷不延长作答时限。若缺少终局，请核查模拟器日志和验证器记录，不能直接按零分计入成绩。

- **整卷成绩**　60 题各 1 局。原生任务完成得 100 分，其余有效结果得 0 分。总分按 60 题等权平均，同一批使用相同的渲染后端。
- **公共报告**　单题的 `score_100` 只表示该题得分。`macro_primary_score` 把七个题数不同的任务族等权平均，仅供分组分析。

在仓库根目录运行[评分脚本](score_exam.py)，传入同一配置、同一试卷版本的原始作业目录。当 `complete` 为 `true` 时，读取顶层的 `score_100`，结果保留两位小数。`null` 表示尚无正式成绩。

```bash
python game_first_exam/benchmarks/gtagym/score_exam.py jobs/gtagym-full
```

分批运行时传入同一模型及渲染后端的所有作业目录。CPU、原生 NVIDIA 和 WSL GPU 成绩分开报告。

## 原生 MCP 调试

本目录的独立 Dockerfile 及 `adapter.py` 的 `serve`、`mcp`、`smoke` 命令，便于在固定上游 checkout 内排查渲染问题。单独调试时，先运行 `adapter.py --source <checkout> serve`，再使用 `adapter.py --source <checkout> mcp --task <catalog-id> --seed <seed> --renderer cpu --output <fresh-private-directory>`。两者应位于同一网络命名空间。选择 `gpu` 时须透传驱动并通过上游硬件检查。调试入口不参与标准试卷评分。

## 直接作答

若环境在第 0 步初始化失败，公共服务可能只返回协议头。控制器须确认本局已关闭，才记录环境故障并结束。此时不请求模型，不提交动作，验分以模拟器封存的故障终态为准。未关闭的服务若缺失动作接口，按协议不兼容拒绝。

直接视觉入口在动作回执丢失、连接中断或超时时，沿用公共客户端的请求编号、预期步数和原始动作，最多再请求三次。服务端按同一编号返回已缓存的结果。重试不重新生成决策，不增加游戏步数，也不延长作答预算。收到明确错误、到达截止时间或始终未取回回执时，控制器报告异常，缺少确认记录的试次不计入成绩。

直接视觉模式以同一冻结目录中的英文指令作为文本目标。由原生 `runEpisode` 返回未叠字的截图，沿用 `GameSession`、键鼠 JSON、模拟时钟和验分器。编码模式保留首帧叠字。图像题保留整局历史，3D 题按 10 组窗口、每次移除 5 组处理。两种目标呈现方式分开报告。

在仓库根目录预览，无需调用模型。正式作答沿用下方的独立验分和整卷重复次数。不同作答模式分开汇总。

```bash
for profile in codex-deepseek game-vlm; do
  harbor run --game-suite gtagym-exam --standard -l 1 \
    -c "configs/harbor/$profile.json" --show-instruction
done
```

[同题运行命令与比较边界](../../../docs/direct_play.md) · [固定控制器接口](direct_player.py)

## Harbor 0.31.0 接入

本卷 v1.2.1 的 60 个任务声明 `coding`、`direct_vlm`。上游重建环境，编码模式首张图含任务，后续程序提交键鼠及等待 JSON。15 道图像题上限 20 步、45 道 3D 题上限 300 步，均为 10,800 秒。直接视觉模式由固定控制器提交模型动作。

使用受限网络。正式汇总校验准备副本和冻结源卷的摘要，按本卷规则计分。历史作业与本版分开统计。

```bash
harbor run --game-suite gtagym-exam --standard --for-agent-type coding --list
harbor run --game-suite gtagym-exam --standard -l 1 -a codex --show-instruction
```

以下回归检查不调用模型。

    python game_first_exam/tests/test_exam_binding.py
    python game_first_exam/benchmarks/gtagym/test_exam.py

### 收卷与独立验分

模拟器完成收卷后，用 episode_evidence.py 对 episode.jsonl 和 final.json 计算 SHA-256。独立验分器先核对这两份文件、冻结实例、请求编号、动作步序、累计奖励和自动结算边界，再按本游戏的规则计分。缺失或不一致的证据按基础设施错误处理。摘要用于检查可信模拟器交付过程中的完整性，无法认证被整体替换的模拟器。录像用于复查，编码失败不影响原生得分。

### 冷启动与资源记录

CPU 渲染器载入城市可能超过监控器发现主容器的 120 秒窗口。标准任务用公共配置 `monitor_start_after = "sim"`，使监控和主容器依赖同一个原生就绪信号。初始化期间仍受模拟器容器的资源上限和就绪超时约束。作答开始后的 10,800 秒预算、物理步长、动作限制和原生胜负条件不变。

### 本版固定输入复测（v1.2.1）

基于 `main@a95d802a`，`python ci_checks/check-games.py` 通过。下表列出 Harbor 0.31.0 在受限网络下的样例。每局启用了资源限制，核对了监控、独立验分和录像帧数。直接作答使用固定回复代替模型请求。本轮未调用模型，样例分数仅用于复核。

| 入口 | 任务 | 步数 | 主分 | 监控样本 | 录像帧数 |
|---|---|---:|---:|---:|---:|
| `coding` | `gtagym-c01-n04-standard` | 1 | 0 | 5 | 2 |
| `coding` | `gtagym-c10-n01-standard` | 1 | 100 | 2 | 2 |
| `coding` | `gtagym-c11-n03-standard` | 2 | 100 | 2 | 3 |
| `direct_vlm` | `gtagym-c10-n12-standard` | 1 | 0 | 2 | 2 |

已用本版独立验分器复核 60/60 题的固定输入记录，包含历史运行和同动作复跑。上表的城市样例验证公共操作与交卷，另见下方按原生任务结算的策略对照。独立 GPU 探针在 `c04-n05` 的相同种子和动作下复核了状态指纹、奖励及终局，首步后图像存在像素差异。表内 Harbor 样例使用 CPU。

#### 五组 3D 任务的可达性抽查

使用上游 `0d8f0fd`、WSL NVIDIA 硬件渲染、低画质、1280 × 720、60 Hz 分步时钟和 `gui-actions-v7`。每组挑选一道题，在相同实例、种子和渲染器下各开一局。表中步数指提交次数。原生成功的回报为 1，主分为 100。原生失败或主动交卷时尚未完成的回报与主分均为 0。

| 任务组 | 题号 | 种子 | 简单脚本 | 结算 | 步数 | 成功脚本 | 步数 | 主分对照 |
|---|---|---:|---|---|---:|---|---:|---:|
| outdoor-road | `c01-n17` | 1365 | 徒步移动 | 提前交卷 | 58 | 步行上车并驾驶至终点 | 93 | 0 / 100 |
| follow | `c03-n06` | 1294 | 原地等待 | 原生失败 | 6 | 骑车控速过弯并保持跟随 | 149 | 0 / 100 |
| chase | `c04-n04` | 1275 | 持续加速 | 原生失败 | 26 | 沿桥追车、并行接人 | 34 | 0 / 100 |
| escape | `c05-n15` | 1357 | 原地等待 | 原生失败 | 11 | 驾驶水上摩托转向避开追捕 | 67 | 0 / 100 |
| air | `c08-n01` | 1234 | 持续向前 | 提前交卷 | 30 | 登机、飞越航点、降落并停稳 | 183 | 0 / 100 |

按上游公开的物理、路线及测试程序离线拟定按键序列。实际回放通过编程入口的 `GameClient`，只读取公共响应。客户端与模拟器分容器运行，提交前固定整串动作，遇到终局即停。每局均由独立断网容器只读复核封存、动作及原生结果，并按首帧加每次提交一帧核对公共录像。这里使用单独的 GPU 回归环境，和上表的 CPU Harbor 样例分开记录。

这五道代表题均有通关轨迹。抽查只证明所测实例在给定条件下可以完成，未将轨迹加入公开题包，45 道 3D 题仍为 `oracle = "none"`。未改变题目、动作上限、原生胜负、分值或 Agent 模式。

**原生复跑的限制。** 在相同的上游版本、种子和 93 步输入下，单独运行两次原生 `GameSession`，`c01-n17` 的角色位置从第 47 步开始分歧。到第 93 步，一次仍在进行，一次到达终点。后一次和接入端的初态摘要、每步状态摘要、回报及终局相符。两次原生画面在第 47 步前就有像素差异。固定种子不能保证这段驾驶操作得到相同结果。两次复跑均保留，未事后设定容差。

**摩托车跟随的资源回归。** 表中使用 6 GiB 模拟器的两次抽查分别为原地等待和使用 `s` 减速。另测一条从第 141 步起使用 `Space` 刹车的脚本。这两条脚本前 140 步的按键相同，前 139 步的状态指纹相同。第 140 步画面中的来车不同，不能把后续差异全归因于刹车方式。对同一条 `Space` 脚本，原 6 GiB 配置在第 144 步及串行复测的第 143 步报环境故障。后一次记录到内存耗尽并终止进程。两次均无有效成绩。将 GPU 副本中该题的模拟器内存改为 12 GiB 后，以原失败按键在第 149 步完成任务。故障前已接受的各步状态指纹均与复测相同。原生回报 1，独立验分 100，录像 150 帧。此次复测容器触及内存限额，交换空间峰值约 2.39 GiB。长时间按住 `Space` 仍可能显著增加墙钟耗时。建议串行运行并预留交换空间。玩家配额、CPU 题包、显存预算及计分均不变。

### 历史版本的固定输入复核（v1.1.4）

基于 `main@a95d802a`，`python ci_checks/check-games.py` 与 Harbor 0.31.0 的 `coding` 入口检查均通过。用固定动作或程序运行 46/60 题，未调用模型 Agent。已完成的试次均核对了资源监控记录、独立验分和录像。

在 CPU 后端提交一次 `{"keys":[],"wait_seconds":0.2}` 后收卷。逐题比对原生 GameSession 桥接输出、客户端画面、状态指纹和得分。这里只覆盖首步。14 题未计入，其中 `c10-n01`、`c11-n07`、`c11-n09` 在高负载下触发上游城市加载的 300 秒超时。此时尚未进入任务选择阶段。另 1 题中止，10 题未启动。

| 任务 | 种子 | 过程 | 判分字段与结果 | 录像 |
|---|---:|---|---|---|
| `gtagym-c01-n04-standard` | 1272 | 1 步，固定输入后收卷 | `score_100` = 0 | 实录 2 帧 |

本地有 2 题出现监控采样时间戳回拨，按记录顺序核对了样本数和容器配额。
