# BurrTools

BurrTools 是用于设计、求解和查看立体榫卯拼图的原生工具，不是原生 LLM/RL benchmark。Game Exam 从已组装的原版示例开始，考察能否用程序找到合法拆解路径，而不是调用原版自动求解器。

**开发套件，不宣称通过难度校准。** 保留三种不同的拆解挑战。首轮试测中 Pelikan Burr 均分 75，高于原定入门上限。

| 任务 | `--family` | 机制 | 零件数 | 参考首次分离 / 完整命令数 |
|---|---|---|---:|---:|
| Pelikan Burr（Dic Sonneveld） | `pelikan-burr` | 长程轴向滑移 | 7 | 98 / 108 |
| Burr-Glar | `burr-glar` | 13 件互锁，逐组拆解 | 13 | 57 / 125 |
| Turning Disassembly | `turning-disassembly` | 四分之一转与连续避障路径 | 3 | 5 / 9 |

命令数来自原版文件的保存轨迹，不保证最短。三题均为 600 秒、400 条格式正确的命令，不支持重置和重试。

## 规则与评分

Agent 读取每个已定向零件的体素、坐标原点与当前分组，操作同组内的任意真子集。`slide` 沿轴移动 1–32 格，原生 `movementCache_0_c` 检查整个路径；`split` 要求沿轴可以无阻挡地移出，之后两侧作为独立小组继续操作。只有 Turning Disassembly 允许 `turn` 和 `counterturn`：复用 `planarScene_c::certifyPath` 检查 agent 给出的连续路径，使用原版样题的间隙和倒角参数；不提供求解、重新组装或编辑接口。

v0.3.0 为 Turning Disassembly 单独冻结 `cubic-turning-diagnostics-v1`。原生路径检查只增加诊断采样输出，不修改通过规则。受阻旋转区分终点重叠、途中碰撞与未能认证；报告段号、段内位置、角度，能定位时给出一对零件。`burr_tools_client.GameClient.check()` 复用执行时的检查，对当前步号只读验证 `turn` / `counterturn`，每局最多 2,000 次、同一 600 秒时限，不扣 400 条执行命令预算；检查单独写入 `path_check` 事件。另两关没有预检接口。

主指标 `separation_score` = `100 × (终局组数 − 1) / (零件数 − 1)`。每次合法拆分只增加一个组并产生一次回报，滑移、碰撞或重复尝试不直接加分。全部拆成单件才算通过；原生规则没有这个百分制结算，分数、预算和客户端是接入层新增。Verifier 从可信终局覆盖的零件集合重新算分；不读取 agent 自报的分数或脚本。

## 构建、隔离与回放

- 模拟器从 [固定提交 `99d0b0e`](https://github.com/burr-tools/burr-tools/tree/99d0b0ebb3737a7bbcd264e9646bf777390d8cf6) 下载并校验 BurrTools 源码，使用同一上游锁定的 Manifold 3.5.2。使用原版 XML 加载器、体素变换、碰撞检测和新版 3D 矢量渲染组件，不安装完整 GUI 或命令行求解器。桥接 GPL-2.0-or-later；源码许可证、依赖许可证与示例说明保留在模拟器。拼图设计归原作者，实例文件仅在模拟器构建时从上游下载，不复制到本仓库。
- 三个静态开局取原版文件首个保存的组装配置，`seed = 0`。旋转题来自上游 `test/data/turning-disassembly.xmpuzzle`。参考动作仅供 oracle。Agent 容器不包含原版谜题文件、参考动作或原版库。运行时按所选配置装配受限网络。
- 使用原版 3D 网格和矢量导出组件绘制 800×480 图像；拆出的组独立排版。`GameSpectator` 输出实时快照，试次结束保留 `artifacts/data/replay.mp4`。图像供观战和回放，不作为 agent 的额外观测。

```sh
harbor run --game-suite burr-tools --standard --list
harbor run --game-suite burr-tools --standard -c configs/harbor/oracle.json \
  --plugin game_harbor:GameRecords --job-name burr-tools-oracle -y
harbor run --game-suite burr-tools --standard -c configs/harbor/codex-deepseek.json \
  --plugin game_harbor:GameRecords --job-name burr-tools-calibration -y
```

## 接入验证

v0.2.1 仅澄清 Turning Disassembly 的支点编码、旋转方向、路径插值与反馈，添加与参考解无关的调用示例。开局、观测、动作、判定、评分和预算不变。

v0.2.1 使用同配置的 DeepSeek Flash high 独立复测 Turning Disassembly 四局：均分 **0.00**，0/4 拆出零件。用原生适配器逐步重放：四局共 718 次旋转尝试，未出现参数错误，均未通过路径检查；早期四局共 1,200 次，其中 344 次支点参数错误、856 次路径未通过检查。早期试次记录的观测标签为 `cubic-voxels-v1`，冻结套件为 `cubic-turning-voxels-v1`；实例摘要仅因标签不同，动作格式相同，早期轨迹可逐步复现。仅复测这一关，不作为全套校准结果。

v0.3.0 使用同配置的 DeepSeek Flash high 独立复测 Turning Disassembly 四局，均为有效 **0.00**，0/4 成功旋转或拆出零件。共提交 21 条正式命令、5,759 次预检：1,111 次参数不合法，2,107 次终点重叠，2,541 次途中碰撞，0 次通过。4,543 次预检发生在初始局面，只有 28 次指定了中间路径点。预检替代了大量正式试错，但未找到可执行的旋转路径；成绩不与旧版合并。

本地回归用 v0.3.0 重放 v0.2.1 的四局动作；排除新增的诊断字段后，逐步状态指纹与终局指标一致。718 次失败旋转中，原生反馈标记 510 次途中碰撞、208 次终点重叠；每次只读检查都不改变状态，且与正式执行的反馈一致。v0.3.0 的 Turning Disassembly Harbor oracle 仍以 9 条命令拿到 100 分。

Harbor 0.23.0 端到端验证：三条参考路径分别在 108、125、9 条命令后得到 100 分，空操作对照均为有效的 0 分，三个参考回放均通过完整解码。

开发阶段使用 DeepSeek Flash high 的观测均分：Pelikan Burr **75.00**（4 局），Burr-Glar **12.50**（2 局），Turning Disassembly **0.00**（4 局）。这些是定稿前的独立试次，不是当前冻结套件的正式重测结果。

## Harbor 0.31.0

`coding`：三维零件组命令，旋转题另有只读路径检查。使用标准客户端和会话截止时间；默认按运行配置装配受限网络，独立离线验分。不同观测条件分别报告。历史校准数据不作为新版本成绩。

可选 `--plugin burr_tools_spectator:GameSpectator` 使用公共 PNG 观战插件，将可信模拟器的末帧写到作业目录 `live/<trial>.png`。
