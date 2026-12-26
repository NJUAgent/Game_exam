# 游戏 standard 任务说明编写指南

新增或修改游戏任务的 `instruction.md` 时，先读本指南，再参考同目录的
[instruction.md.template](instruction.md.template)。最终提交的是填写完成的任务说明；模板不参与运行时拼接，
也不包含任务生成代码。

## 来源与适用范围

上游建议复制最接近的已有任务，再按实际接口编写说明。 [原版贡献指南](https://github.com/mll-lab-nu/embodied-first-exam/blob/main/CONTRIBUTING.md#authoring-a-task)

- 用行内注释展示怎么调用函数、怎么读取返回字段。 [RoboTwin 双积木](https://github.com/mll-lab-nu/embodied-first-exam/blob/main/tasks/robotwin-2/robotwin_2_0_stack_blocks_two-standard/instruction.md)
- 用表格区分查询、执行动作和重置，并说明返回值。 [HumanoidBench walk](https://github.com/mll-lab-nu/embodied-first-exam/blob/main/tasks/humanoidbench/humanoidbench-loco-walk-i00-standard/instruction.md)
- 说明调用失败时动作是否执行，以及如何确认环境进度。 [RoboPaint 临摹](https://github.com/mll-lab-nu/embodied-first-exam/blob/main/tasks/robopaint/robopaint-lettering-diligence-i00-standard/instruction.md)

本仓库的 [MiniHack Room](../../../game_first_exam/tasks/minihack/minihack-room-i01-standard/instruction.md) 和
[River](../../../game_first_exam/tasks/minihack/minihack-river-i01-standard/instruction.md) 是当前游戏示例。

多个 Agent 可复用一份说明。有专属交互说明时，参考[按 Agent 选择题面](../../game_framework.md#按-agent-选择题面)，在任务目录添加正文并在 `task.toml` 声明适用对象。

模板用于现有 `game-standard/2.2`、Harbor 原生 coding agent、隔离游戏服务的任务。
它不是上游官方通用模板，也不适用于直接 LLM、RL、privileged 或 realtime 任务。
原生 CLI/文件提交游戏应参考 [独立模板](../game-submission/instruction.md.template) 与[契约说明](../../game_submissions.md)，不要照抄 live 客户端 API。
其他 benchmark 可以参考结构，但不能照抄 MiniHack 的观测、奖励、步数或网络条件。

## 逐句精简标准

每句话都问：**删掉它，是否会影响模型理解目标、读取观测、正确执行动作、判断何时停止或遵守限制？**
如果不会，就删除或移到 benchmark README。不要为了与其他任务结构相同而增加无用段落。

精简时保留数字和字段之间的关系。例如 MiniHack Room 的 5×5 是房间大小，9×9 是以角色为中心的裁剪尺寸。裁剪数组里的角色在 `[4][4]`。

| 保留在任务说明 | 删除或移到 README / 配置 |
|---|---|
| 目标、影响行为选择的计分规则 | 验证器、日志、录像如何生成与评分 |
| 观测字段、编码、坐标和必要的查看方式 | “保留原生语义”等兼容性声明 |
| 合法动作、必要参数、终止反馈 | 可选请求去重、容器拓扑、协议版本 |
| 重置、步数、时限、资源、资料使用限制 | 种子/日历固定、版本历史、回归结果 |
| 必要交付物，或一句“无需提交文件” | 重复强调最终回复不参与评分、各种不需要的文件 |

最小客户端示例已经展示了如何获取和打印观测，不必重复解释 coding agent 的执行循环。
在 Rules 中用简短条目说明 Agent 通过程序操作游戏，一次程序执行可以连续调用客户端。说明观测返回给程序，由 Agent 通过工具查看所需内容。要求留存主要控制脚本时，给出路径并核对 `task.toml` 的收集配置，同时明确按实际游戏过程评分。
只列完成当前任务需要的方法和参数，写清奖励与 `done` 的含义。公共资源和时间段落由规范化工具维护，避免任务说明与实际限制不一致。

方法的用途、必要参数和典型返回值就近写在代码注释中，例如在 `step()` 边上说明如何传入并更新步号。多个方法共享的返回字段、地图尺寸之间的关系等可以各用一段正文写清。字段很多且需要按列查找时，例如关节状态索引，表格更方便。

## 写之前先核对

| 要填写的内容 | 事实来源 |
|---|---|
| 目标、原生动作效果、奖励、结束条件 | 固定版本的原生环境源码与任务定义 |
| 实际可见字段、动作名称、图像入口 | 当前 adapter 的 `spec()` / `observe()` 与公共客户端 |
| 返回字段、去重、终局后行为 | 公共服务和客户端，而不是原生 `env.step()` 的假定返回值 |
| 原生参数、种子、日期等条件 | 冻结实例与游戏专属配置校验 |
| 主指标、成功或成就的含义 | 游戏 `metric_rules.py`、`metric_spec` 和 reducer |
| 时间、网络、资源 | `task.toml`、`scripts/task_resources.toml`、实际容器配置 |

不要根据历史对话或其他任务猜接口。没有全局胜利条件的游戏，不要强行写“成功/失败”；
例如成就类游戏应解释原生指标，辅助里程碑只能作为单独字段。

## 按什么顺序写

1. **任务概述**：交代 Agent 控制什么、开局可见的场景、通过哪个客户端操作，以及哪个可观察事件表示完成。写到 Agent 能理解任务即可，具体接口字段留在客户端章节。
2. **Rules**：程序控制、重置权限、动作上限、影响行为的计分规则和必要交付要求。可见信息在观测节说明，不重复写。
   从该任务配置确认原生动作上限、是否另有公共 `max_steps`，以及 `[agent].timeout_sec`。分别写清来源，时间数值由 `Time limit` 段落统一生成。
   种子、模拟器日期及其固定机制放在 README 和配置中；只有 Agent 操作必需的信息才进入任务说明。
3. **Client**：可用的最小 Python 示例，包含连接、读取 spec、读取观测、动作调用方式。
   在对应调用旁用行内注释说明参数约定、返回值或是否消耗动作。代码本身已经表达的内容可以省略。
   在示例中展示所用方法和返回字段。用一两个典型返回值说明字段如何用于下一次调用，并标明示例省略的部分。
   示例动作标为语法示例，不把动作序列写成参考解法。
4. **Observations**：字段含义、数组尺寸、坐标/编码、图像保存或查看方法。
   只说明实际提供的信息；图像返回给程序不代表自动进入模型上下文。
   检查公开返回值和 Agent 容器可读内容。说明角色坐标等原生公开字段的来源，隐藏地图、随机状态和参考解法留在评测边界内。
5. **Actions and feedback**：合法动作、参数约定、当前步号、公开反馈和停止条件。
   核对每次调用执行多少动作、返回几份观测、等待时环境是否推进，以及各计时字段的单位和起点。实际提供图像时，再注明分辨率和帧率或每次返回的帧数。
   有动作上限时，核对到达目标与耗尽预算发生在同一步时的判定。动作响应丢失时，先读最新观测再决定下一动作。
   不要求模型每回合输出固定 JSON，也不强制一轮模型调用只执行一个动作。
6. **公共末尾段落**：按下节维护外部资料、资源与时间限制。

同一个事实尽量只写一次。说明接口需要的符号、单位和坐标不是解题提示；
目标位置、参考路线、规划算法和参考代码不得作为任务特定提示加入。
任务本身明确提供的目标图像或目标坐标按原生定义说明，不额外补充隐藏状态。

## 哪些内容放在 README

- 原生兼容性对照、源码来源、依赖版本、资产摘要。
- 种子/日期固定的实现原因、已知复现限制。
- 内部指纹、收集、验证器及录像的审计实现。
- 可选请求 ID 的去重语义，包括重复请求返回原响应还是当前状态。
- 历史版本、回归结果、模型运行记录和实验边界。

Agent 必须知道的评分规则、可见反馈、重置权限和操作限制仍留在 `instruction.md`。
不能把必需的接口说明移到只供维护者阅读的 README 后，让 Agent 自己猜。

## 公共段落与冻结流程

- `## External material`：与 `task.toml` 的网络声明一致。白名单任务使用公共文本；
  开放网络任务可以保留自己的真实使用规则。不要因为示例开放网络就照抄该权限。
- `## Resources`：由 `scripts/task_resources.toml` 和规范化工具维护，不手改任务资源数字。
- `## Time limit`：由任务的 `[agent] timeout_sec` 生成，放在最后。主体引用此节，不另写一套秒数。
- 时间段落按任务声明的协议区分 live episode 和文件提交。声明 `metadata.monitor_start_after` 的任务还会说明原生初始化先于会话监控启动；不要在正文另写冲突的启动计时说明。
- 有其他专门结束策略时，先核对服务支持，再按现有协议填写；不要仅靠 prompt 宣称已实现。

填写模板的 `{{...}}` 占位符，删除作者注释及不适用条目，然后执行现有工具。
下面的路径是占位示意；在本项目用工作区虚拟环境中的 Python：

```bash
python scripts/task_conventions.py tasks/<benchmark>/<task>
python scripts/task_conventions.py --check tasks/<benchmark>/<task>
python scripts/run_games.py --suite <suite> --validate-only
git diff --check
```

规范化工具生成公共段落并刷新任务 `DIGEST`。如果提示词变化，更新所属套件的版本与说明，
不要把旧模型运行标成新提示词的结果。只修改说明时不需要重建未变更的运行时镜像，
也不默认触发付费模型重跑。

## 发布前检查

- [ ] 每句话通过上述精简标准，无架构宣传、实现背景或重复说明。
- [ ] 无未填写的占位符、作者注释或参考解法。
- [ ] 客户端例子符合真实方法签名，动作示例不会被误认为固定路线。
- [ ] `done`、原生成功和评分不是未经核对的同义词。
- [ ] 明确区分“允许读取的观测”“程序输出给模型的内容”和“观众回放”。
- [ ] 未凭空增加重置、批量接口、图片输入、逐步奖励或输出文件要求。
- [ ] 网络、资源、时限与配置一致，公共段落未重复。
- [ ] 规范化检查、套件预检通过，摘要和版本已更新。
- [ ] 历史回归记录仍绑定旧配置；说明是否对新版 prompt 运行过真实模型。
