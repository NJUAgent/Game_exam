# Harbor Agent 配置

这些 JSON 文件使用 Harbor 0.31.0 的原生作业格式。一次选择一个 Agent 配置，由游戏入口或 `-p` 指定任务。可在启动命令后加 `--show-instruction` 核对题面。

| 文件 | 用途 |
| --- | --- |
| [oracle.json](oracle.json) 和 [nop.json](nop.json) | 参考程序与空操作对照，无需模型密钥 |
| [deepseek-harness-native.json](deepseek-harness-native.json) | Harbor 内置的 DeepSeek Harness，使用 `DEEPSEEK_API_KEY` |
| [codex-deepseek.json](codex-deepseek.json) 和 [claude-deepseek.json](claude-deepseek.json) | 两种编码 Agent 的配置示例，需分别核对所用 CLI 的认证与提供商设置 |
| [direct-llm.json](direct-llm.json) | 固定控制程序将标准 Room 的公开文字观测交给模型，每次返回一个动作 |
| [game-llm.json](game-llm.json) 和 [game-vlm.json](game-vlm.json) | [支持多模式的试卷](../../docs/direct_play.md)的直接文本与视觉配置，使用 `OPENAI_API_KEY`。双席任务通过 `run_pair.py` 启动 |
| [direct-vlm.json](direct-vlm.json) | 原有短枚举动作模板，实际图像评测请选用支持视觉的模型和适合游戏动作长度的输出上限 |
| [cua.json](cua.json) 和 [cua-viewer.json](cua-viewer.json) | 画布输入和窗口操作模板 |

## 准备工具

默认受限评测会在开局前检查工具版本。使用 [Harbor 内置的 DeepSeek Harness](../../docs/deepseek_harness.md) 前，先运行 `python scripts/prepare_dsh_image.py`。Claude Code 使用 `bash images/agents/claude-code/prepare.sh` 准备工具镜像。Codex 直接使用主镜像中的预装版本。预装工具通过 Harbor 的 `skip_install` 跳过试次内安装。

## 配置与凭据

`agents[].model_name` 选择模型，`agents[].kwargs.version` 在对应 Agent 支持时指定工具版本。模型别名可能随提供商更新。多份 `-c` 中的 Agent 列表会追加。要保留 Agent、版本和工具限制，复制一份配置并修改其中的模型名。使用 `-a` 会替换原 Agent 配置。

只在本地提供凭据，不把密钥写进 JSON、任务文件、镜像或命令行。参考[环境变量示例](../../.env.example)。工具开关和网络权限分别生效，详见[运行说明](../../docs/protocol/running.md)。

以下命令仅预览分发的题面。移除 `--show-instruction` 并完成启动确认后，会调用真实模型并可能产生费用。

```bash
harbor run --game-suite minihack --standard --family room \
  -c configs/harbor/deepseek-harness-native.json \
  --plugin game_harbor:GameRecords --show-instruction
```
