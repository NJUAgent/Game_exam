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

例如 `harbor run -p game_first_exam/tasks/minihack -i minihack-room-i01-standard -a oracle`。指定任务根目录或已登记的游戏目录时，从套件索引筛选，只装配选中的任务。未登记的新题可以用 `-p` 直接指定单题目录。普通 Harbor 数据集沿用原生入口。Harbor 合并配置后，Docker 使用游戏环境子类封存输出和记录网络权限，其他后端保持原选择。

- `restricted` 使用 Harbor 的 Agent 阶段出站策略。在线交互任务允许内部主机 `sim`，其余任务默认 `no-network`。Direct、CUA 和原生 DeepSeek Harness 的示例配置由 Harbor 0.31.0 根据模型端点推断域名。游戏 Docker 环境复核生效的白名单，模型域名最多允许 `api.deepseek.com`、`api.openai.com`、`api.anthropic.com` 中的一个。显式指定 `extra_allowed_hosts` 或 `--allow-agent-host` 会覆盖自动追加，若与已解析的模型端点冲突则拒绝启动。受限评测拒绝对 environment 和 verifier 追加域名。
- `public` 使用原任务的公网配置。不会自动启用 agent 关闭的搜索工具，也不会改变评分器网络。
- 框架在 `jobs/prepared` 生成独立副本，同步本轮任务说明与摘要。使用 `--plugin game_harbor:GameRecords` 时，`game-provenance.json` 的 `runtime.game_network` 记录实际模式。请分开报告两种实验条件。

使用游戏 Docker 环境和 GameRecords 时，从 `game-provenance/1.2` 起，`runtime.agent_extra_allowed_hosts` 保存显式设置，`runtime.network_policies` 按试次保存 Harbor 在 Agent 和 verifier 阶段应用的容器权限。`runtime.agent_model_hosts` 汇总受限 Agent 获准访问的模型域名，排除内部的 `sim`。空数组表示没有额外模型域名，公网或记录缺失时为 `null`。

`game-report/summary.json` 中的 `trials[].network` 按来源区分显式授权 `explicit_model_hosts`、Harbor 自动追加的 `inferred_model_hosts` 和无法归因的 `unknown_model_hosts`。只有额外授权与运行时记录的容器内 Agent 模型域名 `runtime.harbor_inference_host` 相符，才归入自动追加。复查时无需读取本机凭据。来源未知、记录缺失或与锁定配置冲突时，报告标明审计缺项，保留有效游戏分数。这些字段只记录容器阶段权限，无法据此推断实际请求、宿主机模型调用或外部窗口操作。

单独执行 `scripts/prepare_games.py` 时传入 `--game-network` 或导出同名大写环境变量 `GAME_NETWORK`。已经生成的任务和旧 job 不会随开关改变。直接用原生 Harbor 的 `-c` 运行已生成配置时，执行该副本的网络策略，切换模式请重新准备。未加载本项目扩展的原生 Harbor、直接运行 Docker 和其他项目不受该开关管理。

这些检查适用于默认游戏 Docker 后端。自定义后端需要单独验证隔离能力。带独立网络的模拟器与后台服务由任务 Compose 管理，Agent 的白名单不能替代这些服务自己的网络配置。限制适用于模型执行任务的阶段。拉取镜像和受信任的 harness 安装仍可能联网。模型服务和 Agent 共享容器，域名放行不能区分同容器里的调用者，也无法控制服务端自行检索。模型 API、工具权限和凭据需要单独管理。API 凭据从本地环境提供，不应放入任务和版本控制。

monitor 的采样结果和 resource_enforced 字段决定哪些额外限制实际生效。该记录不替代 Docker 自身的 CPU/内存限制。正式比较需固定 budget、agent、模型、观测 profile 和重试政策。

## 收集与结果

Harbor 按 verifier.collect 的顺序结束或封存运行、收集可信记录，然后在独立 verifier 中评分。GameRecords 派生汇总检查实例与代码指纹、完整性、重复局和故障分类。不要删掉失败局再计算成功率。

保留整个 job 与 jobs/prepared 冻结副本；旧报告使用旧代码/版本解释。正常评测默认不重试；重跑必须说明原因并保留原始尝试。
