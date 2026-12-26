# DeepSeek 官方 Harness

Game Exam 使用 Harbor 0.31.0 内置的 `deepseek-harness`。由 Harbor 调用官方 DSH 的 headless 模式，管理模型、权限、超时和轨迹。[原生配置](../configs/harbor/deepseek-harness-native.json) 固定 DSH 0.3.0-rc.4，默认模型为 `deepseek/deepseek-flash`，推理强度为 high，关闭原生网页搜索。单轮输出预算由 `kwargs.max_tokens` 控制，默认 40,000。任务时限由 Exam 单独指定。

## 准备一次，跨任务复用

在项目根目录执行以下命令。准备工具无需模型密钥。

```bash
python scripts/prepare_dsh_image.py
```

脚本构建 Node 24.22.3 和 DSH 工具镜像，断网检查版本，然后生成 `jobs/prepared/dsh-native-prebuilt.json`。同一 Docker 主机可用 `--reuse` 从已有镜像重新生成配置。无法拉取 Node 基础镜像时可使用 `--from-npm`，由本机 npm 为 Docker 引擎准备 Linux arm64 或 amd64 工具。验版使用 `python:3.12.10-slim-bookworm`。

生成配置绑定本地镜像 ID，通过 Harbor 的只读 image mount 挂载 `/opt/game-exam-dsh` 和 `/root/.local/node/bin`，并启用 `skip_install`。适用于以 root 运行且使用 glibc 的 Linux 主镜像，Docker 需支持 image mount。在另一台 Docker 主机上重新准备，不要提交生成配置或密钥。

## 断网检查

这一步仅检查 MiniHack Room 的准备流程，不执行模型、游戏控制或评分。

```bash
harbor run --game-suite minihack --standard --family room \
  -c jobs/prepared/dsh-native-prebuilt.json \
  --install-only --ae DEEPSEEK_API_KEY= --job-name room-dsh-install
```

## 真实评测

在本地配置 `DEEPSEEK_API_KEY` 后执行。此命令会产生模型费用。

```bash
harbor run --game-suite minihack --standard --family room \
  -c jobs/prepared/dsh-native-prebuilt.json \
  --plugin game_harbor:GameRecords --job-name room-dsh-native
```

默认受限评测也可以直接传入 `-c configs/harbor/deepseek-harness-native.json`。启动器会解析默认工具镜像并检查版本，镜像缺失时在开局前报错。只有执行阶段可访问获准的模型主机和任务声明的游戏服务。详见[网络策略](protocol/running.md#框架网络开关)。

在试次目录查看 `agent/dsh-events.jsonl` 和 `agent/trajectory.json`。原生得分以 `verifier/reward.json` 为准，汇总见作业目录中的 `game-report/REPORT.md`。保留原始日志、镜像 ID 和配置，分开报告不同 Agent 或版本的结果。
