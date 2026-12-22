# 游戏框架

公开仓库只包含游戏及它们的共用依赖。使用与完整说明见 [README](../README.md)。

## Harbor 原生启动与记录

`harbor run --game-suite <suite> --standard -c <agent-config>` 经过 `scripts/efe.py` 的任务筛选与 `prepare_games.py` 的预检/文件准备，随后交给原生 Harbor 0.23.0 执行。Agent、模型、工具权限和配置合并均沿用 Harbor。普通 `-p`、`-c` 源参数在不指定游戏筛选时原样传递。

Harbor 保存 config、lock、result、agent 和 verifier 记录。`game_harbor:GameRecords` 是可选的原生 job plugin，仅增加实际镜像来源和派生游戏报告。它不代理模型请求、不篡改原始结果，不把不同模式混成一个分数。历史报告按保存的代码指纹重算，不能使用新算法默默覆盖旧成绩。

## 网络隔离检查

冻结游戏在准备时由 `game_preflight.validate_network` 检查。Docker 作业通过 Harbor 的 `environment.import_path` 加载 `game_docker:GameDockerEnvironment`。直接传任意 `-p` 或外部配置的原生 Harbor 调用不会自动获得这个适配。使用游戏筛选入口或 `prepare_games.py` 生成的配置，并保留其环境设置。

- 独立评分环境在 `[verifier.environment]` 和 `[verifier]` 都声明 `no-network`。使用 Harbor 自带的 Compose 覆盖文件，将评分服务固定为 `network_mode: none`，无需动态代理。评分数据通过 Harbor 文件传输进入容器。
- `[environment]` 采用 `scripts/set_agent_egress.py` 中的 `SETUP_HOSTS`，`agent.run()` 使用较窄的 `HOSTS`。Harbor 负责代理、DNS 和策略切换，游戏客户端通过回环访问模拟器。资源监控容器保持断网。白名单限制出站连接，允许的模型和依赖站点仍能接收请求。
- 优先使用 Harbor 0.23.0 原生过滤器。若内核探测失败（例如 WSL2 缺少 `NFT_FIB_INET`），在临时目录复制同一版本的 sidecar，将两条本地地址判断限定为回环出口，保留其余规则。先在隔离容器加载规则，失败则停止。不会修改宿主机防火墙或已安装的 Harbor。
- 在装好项目和 Linux Docker 的环境下运行 `GAME_DOCKER_TESTS=1 python game_first_exam/tests/test_game_network.py`。测试用本地 HTTP 服务验证允许和拒绝的域名在阶段切换后对调，并检查评分容器只有 `lo`。不调用模型。Docker 可能需要拉取基础镜像。

## 数据流和信任边界

标准模式的数据流：

```text
instruction.md → Harbor 原生 coding agent → agent 写的程序
                                              ↓ game_client
                                          可信 sim 服务
                                              ↓ adapter
                                          原生游戏引擎
                                              ↓ 封存记录
                      Harbor 收集 → 隔离 verifier → reward.json
```

`runtime/server.py` 管理动作序号、去重、公共预算和可信封存；`benchmarks/<game>/adapter.py` 管理原生环境、观测、原生动作和原生结束。`grade.py` 检查可信 final 的结构和实例绑定，`metric_rules.py` 检查专属语义；这依赖容器隔离和收集顺序，不宣称任意轨迹都被逐步重放证明。

不要把指纹、原生内部状态或审计帧自动放进 agent 观测。允许看到什么由 instance 的 observation profile、adapter 和 instruction 共同定义。配置校验路径来自宿主可信注册表，不能来自 agent 的输入。

## 目录职责

- `game_first_exam/runtime/`：游戏公共协议、预算、错误类型、评分、录像和 reducer。
- `game_first_exam/runtime/modes/`：独立的 privileged 和 realtime 执行方式。
- `game_first_exam/benchmarks/`：五个原生环境的薄适配器、专属 schema、指标和依赖。
- `game_first_exam/tasks/`：自包含冻结任务；运行不依赖宿主源码路径。
- `shared/connection/`：从上游原样保留的就绪等待、地址选择和连接处理。
- `images/connection-files/`、`images/monitor/`：共用连接镜像与资源监控。
- `scripts/`：任务选择、规范化、确定性文件镜像、准备和结果分类/汇总。
- `ci_checks/`、`game_first_exam/tests/`：全套件预检、共享契约与原生等价性验证。

机器人任务、专属实现和镜像已移除。网站及其命令构建前端不在此仓库；保留上游版权与必要的历史标识。

## 扩展边界

新游戏先实现 Adapter 的构造、spec/observe/step、metrics/success、fingerprint/frame 和 close；只读方法不得改变状态或 RNG。`step` 返回增量 reward，原生 terminated/truncated 与公共预算原因分开。模型非法动作、原生失败、环境异常和基础设施异常应能在报告中分辨。

新增游戏一般只增加 adapter、专属 schema/metric_rules、冻结任务、files-only 镜像、套件和固定环境测试。新 reducer 需要独立标识和版本。不要为了可能的多 agent/实时需求扩展所有同步 step 接口；先实现并验证一个明确的执行模式。

标准任务说明参考 [模板](templates/game-standard/README.md)；模式差异见 [执行模式](game_execution_modes.md)。原生任务、种子、评分和观测限制以实际冻结文件为准。
