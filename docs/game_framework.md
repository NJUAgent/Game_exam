# 游戏框架

运行命令见[快速开始](../README.md)。Harbor 0.31.0 负责作业配置、Agent、容器生命周期、超时、收集和原始记录。游戏框架负责选择和装配题目、绑定允许的接口、核对证据并汇总成绩。

## 从入口到报告

1. [efe.py](../scripts/efe.py) 为 `harbor run` 加载游戏入口。`game_selection.py` 根据套件或任务路径筛选，`game_exams.py` 读取冻结的任务信息。普通 Harbor 任务沿用原生流程。
2. [game_registry.py](../scripts/game_registry.py) 从[可信注册表](../configs/game_benchmarks.toml)获取每个 Benchmark 的配置校验和任务装配模块。`game_preflight.py` 检查实例、评分、文件绑定和跨任务一致性。
3. [prepare_games.py](../scripts/prepare_games.py) 准备镜像和独立任务副本，选择题面和网络策略。[game_offline.py](../scripts/game_offline.py) 复用 Harbor 构建缓存，在首局前固定镜像并校验工具。[game_docker.py](../scripts/game_docker.py) 复用 Harbor 的出站控制，校验本局的容器和网桥并封存输出。
4. Harbor 启动 Agent、收集记录，再由独立 verifier 评分。Harbor 保留 `config.json`、`lock.json`、`result.json` 和试次日志。可选的 [GameRecords](../scripts/game_harbor.py) 增加来源记录和派生报告。汇总时核对试次完整性、运行条件、异常分类及评分代码指纹。

## 数据流和信任边界

标准模式的数据流：

```text
instruction.md → Harbor Agent → 控制程序
                               ↓ game_client
                           可信 sim 服务
                               ↓ adapter
                           原生游戏引擎
                               ↓ 封存记录
       Harbor 收集 → 隔离 verifier → reward.json
```

`runtime/server.py` 管理动作序号、去重、公共预算和可信封存；`benchmarks/<game>/adapter.py` 管理原生环境、观测、原生动作和原生结束。`grade.py` 检查可信 final 的结构和实例绑定，`metric_rules.py` 检查专属语义；这依赖容器隔离和收集顺序，不宣称任意轨迹都被逐步重放证明。

[ALE](../game_first_exam/benchmarks/ale/README.md) 的编码题在同一 Agent 阶段内允许三次提交。`ale_exam.py` 复用标准客户端装配检查，并校验专用控制器服务。GameDocker 在该阶段开始和结束时通知 `sim`，由其按共享截止时间管理逐局 `Game` 和只读代码快照。三个一次性 worker 仅接入本试次的隔离后端网桥。独立 verifier 核对逐局证据并选出最高分。

不要把指纹、原生内部状态或审计帧自动放进 agent 观测。允许看到什么由 instance 的 observation profile、adapter 和 instruction 共同定义。配置校验路径来自宿主可信注册表，不能来自 agent 的输入。

## 按 Agent 选择题面

[标准 Room](../game_first_exam/tasks/minihack/minihack-room-i01-standard/task.toml) 的任务配置示例

```toml
[metadata.agent_instructions.by_type]
coding = "instruction.md"
direct_llm = "instructions/direct_llm.md"
```

[game_instructions.py](../scripts/game_instructions.py) 依次查找 `by_agent`、`by_type` 和默认的 `instruction.md`。普通题目只需默认文件。若[Agent 配置](../configs/game_agents.toml)声明了输入变体，必须有专属题面，且观测、动作和时钟等声明必须匹配。可在启动时加 `--show-instruction` 预览。

## 需要实现哪些文件

- **新增 Benchmark**。在 `game_first_exam/benchmarks/<id>/` 放置原生适配器、实例校验、指标与固定依赖，登记可信模块。同步客户端环境复用 [client_exam.py](../scripts/benchmark_tools/client_exam.py)。只读调用不得推进环境或随机数。动作返回增量奖励，区分原生终止、原生截断和框架预算。需要独立评测源文件的项目可参考[文件提交接口](game_submissions.md)。
- **新增 Exam**。在 `game_first_exam/tasks/<id>/<task>/` 固定实例、[题面](templates/game-standard/README.md)、容器、资源、参考解和验收逻辑。加入[套件](../configs/game_suites/)，运行 `python scripts/task_conventions.py <task-dir>` 更新摘要。不同权限和时钟的使用条件见[执行方式](game_execution_modes.md)。
- **新增 Agent**。优先复用 [Harbor 配置](../configs/harbor/README.md)。自定义实现通过 Harbor 的 Agent 接口加载，决策逻辑由各 Agent 负责。`scripts/agents/common/` 提供可选的模型请求、安装和轨迹工具。`direct/` 和 `cua/` 展示文本、视觉或窗口操作。当前只给标准 Room 配置了专属文本题面，视觉和窗口模板尚无绑定任务。

修改公共运行时代码后，同步更新受影响的 `FILES.json`、版本、镜像引用及任务摘要。运行[验证流程](VALIDATION.md)，确认其他套件不受影响。隔离、网络和记录边界见[运行说明](protocol/running.md)。
