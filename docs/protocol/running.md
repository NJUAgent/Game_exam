# 运行游戏

入口、认证、结果目录和测试命令见 [根 README](../../README.md)。使用 Harbor 0.31.0 的 Agent 接口。内置 Agent 和自定义 Agent 共用同一入口。可用配置见 [Agent 示例](../../configs/harbor/README.md)。

## 镜像与平台

`prepare_games.py` 从 `FILES.json` 组装确定性的文件镜像并加载本地 Docker。移动字节一致的连接源码到 shared/connection 不改变连接镜像摘要。游戏任务的引擎镜像按 Dockerfile 安装冻结依赖。

推荐 Docker containerd image store，保证本地加载的 OCI 镜像可以按摘要被 COPY --from 解析。classic overlay2 store 可能仍向注册表请求相同摘要，此时需要配置支持的 image store，或由维护者发布完全相同内容的镜像；不能把 digest 改成任意浮动 tag 绕过。

`ghcr.io/mll-lab-nu/efe:*` 是继承的固定引用。游戏文件镜像可按源码本地构建，不表示已上传组织镜像仓库。monitor 是独立基础镜像依赖，首次运行仍需能取得其固定引用。Linux/AMD64、Linux/ARM64 的原生包可用性并不总相同；本地测试结果与 GitHub 的 Linux runner 结果应分别记录。

TextWorld 的冻结游戏经原生 Jericho 执行；不调用异构 wheel 中的游戏生成程序。MiniHack 使用固定 NLE/MiniHack 和模拟器日历设置，详情见游戏 README。

## 时间、网络与资源

Harbor 的 agent 超时包括模型调用和工具执行；服务预算不延长外层截止。标准模式的请求按次提交，游戏时钟由 Benchmark 决定。MiniHack 在动作之间等待。Crafter realtime 首次请求开始服务计时、首次计划开始游戏时钟，后台控制程序在工具调用结束后应持续运行。

### 框架网络开关

安装 Game Exam 的 Harbor 扩展后，使用 `harbor run --game-suite ...`、`--core`、`--all` 或 `-p <游戏任务目录>`。按优先级读取 `--game-network`、Shell 环境变量 `GAME_NETWORK`、工作目录或仓库的 `.env`，缺省为 `restricted`。未知值会报错。

例如 `harbor run --game-suite minihack --standard --family room -a oracle --plugin game_harbor:GameRecords`。框架只改写本次任务副本，保留原始 Exam、游戏规则和评分。普通 Harbor 数据集沿用原生入口。

#### 准备与执行

1. 评测前，在可信的 Docker 主机准备依赖。启动器预取 Harbor 内核探测镜像，Job 插件借用 Harbor 的构建缓存准备本轮的主容器、游戏服务、监控、独立评分器和出站控制容器。构建和拉取可能联网。应先审核新 Benchmark 的构建文件，避免把密钥放进构建上下文。
2. `restricted` 在首局前锁定本地镜像 ID，并在断网容器内核对所选 CLI 版本。内置 DeepSeek Harness 先运行 `python scripts/prepare_dsh_image.py`，Claude Code 先运行 `bash images/agents/claude-code/prepare.sh`。工具通过 Harbor 的只读镜像挂载提供。Codex 复用游戏主镜像中的预装版本。三者均启用 `skip_install`。缺少工具或版本不匹配会中止启动。
3. 每个 trial 使用独立 Docker Compose 项目。启动前检查 Compose 最终配置，启动时禁止构建和拉取，启动后检查实际容器、网络及镜像 ID。需要支持 [Docker 隔离网桥](https://docs.docker.com/engine/network/port-publishing/#gateway-modes) 和 Harbor 出站控制的 Linux Docker 引擎。工具挂载还需要 Docker image mount。能力不足时直接报错，不会自动切回公网。

| 阶段或组件 | 默认允许的通信 |
|---|---|
| 环境和 Agent 准备 | 断网。主容器与 Harbor 原生出站控制容器共用网络命名空间 |
| Agent 执行 | 有 `sim` 时允许访问它。模型 Agent 可额外访问一个获准的模型主机。Oracle 无模型出口 |
| 游戏及辅助服务 | `sim` 只接入本局内部网络。存在后端时，执行器、游戏服务器等仅连接独立的后端网桥 |
| 收集与评分 | Agent 恢复断网。独立 verifier 全程断网，资源监控容器使用 `network_mode: none` |

Harbor 根据容器内 Agent 的推理端点解析模型主机。可选域名为 `api.deepseek.com`、`api.openai.com`、`api.anthropic.com`。显式指定 `extra_allowed_hosts` 或 `--allow-agent-host` 会覆盖自动追加，配置必须与解析出的端点一致。仅出站控制容器在需要模型时额外连接可出网网桥。环境、评分器不能增加域名。自定义后端、额外 Compose 覆盖及宿主机直接调用模型的 Agent 不满足此策略。

隔离范围是本局评测容器。宿主机的调度、构建、外部人工操作和模型服务端的工具调用不在此范围内。Harbor 的授权粒度是主机名，同一 Agent 容器内的程序共享权限，无法限制到特定进程或 HTTP 路径。正式评测还需关闭服务端联网工具。API 凭据只在运行时提供。

#### WSL2 上的受限运行

使用相同的 Harbor 0.31.0 命令，无需修改 WSL 内核或 Harbor 安装目录。原生探测成功时直接使用 Harbor 的出站控制镜像。只有 Docker 引擎运行在 WSL2 且内核明确缺少 `CONFIG_NFT_FIB_INET` 时，启动器才会在临时目录中根据已核对 SHA-256 的 Harbor 规则构建兼容镜像。

兼容规则只对经 `lo` 发往 `127.0.0.0/8` 或 `::1` 的流量保留本地地址例外。DNS 重定向和解析器保护仍然优先。切回断网时，内核先拦截非回环流量以及对解析器的请求，再等待代理重载，避免旧许可残留。此限制也覆盖代理已建立的连接。主容器不授予 `NET_RAW` 或 `NET_ADMIN`。

启动器在一次性的 `--network none` 容器内核对镜像中的策略脚本，实际执行断网、仅允许 `sim`、再次断网。版本、规则、内核或探测结果不符合要求时停止启动。受限作业仅使用通过探测并锁定的镜像 ID。复核时可检查 `runtime.network_policies` 中的 `isolation.agent.egress_policy` 和 `isolation.verifier.egress_policy`，兼容路径的值均为 `harbor-0.31.0-wsl2-loopback`。

远程对手任务禁止使用 `public`。参考程序遇到回复连接中断时，在原时限内以相同动作、步号和请求编号重试。模拟器按编号返回已缓存的结果，不重复执行已接受的动作。

#### 复核与调试

- 使用 `--plugin game_harbor:GameRecords`。从 `game-provenance/1.4` 起，`game-provenance.json` 的 `runtime.network_policies` 记录各试次 Agent 和 verifier 的策略、阶段切换、桥接网络 ID、服务挂载网络和实际镜像 ID。它记录生效的权限，不记录网络流量。
- `game-report/summary.json` 中的 `trials[].network` 区分显式、自动和来源未知的授权。受限记录缺失、桥接网络冲突、未恢复断网时，报告标注审计缺项，保留原生得分。历史记录按原有版本解释。
- `public` 显式采用原任务网络配置，仅用于允许公网的实验。与受限评测分开报告。切换模式需要从原始任务重新装配。单独使用 `scripts/prepare_games.py` 时也可指定 `--game-network`，再用本仓库的 Harbor 入口加载生成的 JSON。旧版受限副本请重新生成。
- 未加载本项目扩展的原生 Harbor、直接运行 Docker、其他项目不受该开关管理。

monitor 的采样结果和 resource_enforced 字段决定哪些额外限制实际生效。该记录不替代 Docker 自身的 CPU/内存限制。正式比较需固定 budget、agent、模型、观测 profile 和重试政策。

## 收集与结果

Harbor 按 verifier.collect 的顺序结束或封存运行、收集可信记录，然后在独立 verifier 中评分。GameRecords 派生汇总检查实例与代码指纹、完整性、重复局和故障分类。不要删掉失败局再计算成功率。

保留整个 job 与 jobs/prepared 冻结副本；旧报告使用旧代码/版本解释。正常评测默认不重试；重跑必须说明原因并保留原始尝试。
