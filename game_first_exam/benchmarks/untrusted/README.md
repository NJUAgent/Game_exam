# Untrusted

`coding`：读取原版关卡源码，在标记区域内编写 JavaScript，一次提交后用 `GameClient.step()` 控制角色。v3.0.0 开放九关的块和行内编辑，不预设传送门、路径或守门员策略。每局 1,200 秒，死亡或原生离场结束，不能重开。原生引擎保留角色、关卡校验、物品、碰撞和 `onExit`。测试套件仍为 development，旧版的难度与实测分数不适用于新版。

```sh
harbor run --game-suite untrusted-eval --standard --list
harbor run --game-suite untrusted-eval --standard -c configs/harbor/oracle.json \
  --plugin game_harbor:GameRecords --job-name untrusted-eval-oracle
```

| 套件 | 关卡 | 命令数（含提交） |
|---|---|---:|
| `untrusted-eval` | Crisp’s Contest、Trapped、Labryinth、Soccer | 256 / 512 / 512 / 512 |
| `untrusted` | Three Keys、Crisp’s Contest、Pointers、Lasers | 256 |
| `untrusted-navigation` | Robot Navigation、Robot Maze | 256 |
| `untrusted-dynamic` | Trapped、Labryinth、Soccer | 512 |

`untrusted-eval` 复用上述关卡，选关依据是旧版每关四局实测中未达到 100% 通关率。按观测配置分别报告，不重复累计重叠任务。

## 编辑、计时和评分

- `EDIT ` 后接 UTF-8 JSON 数组的标准 Base64，完整动作至多 3800 个字符。按源码顺序传各标记的替换字符串或 `null`（保留原文）。固定包装代码在原版编辑器执行；参赛代码只进 QuickJS 0.32.0 WASM，局部变量按各题说明传入，跨回合状态可用闭包和对象属性。通过带类型的句柄和 JSON 访问游戏方法，不共享浏览器对象、原型、私有字段或文件系统。每个 VM 16 MiB，每次回调限 2 秒、4096 次 API 请求。与原版不同，不能任意访问外层词法环境；Soccer 支持替换两种防守函数。绘图关卡额外显示本人提交代码产生的绘图指令。
- 保留原生禁词、两次试运行、布局检查和回调校验。上游 Trapped 将 `validateLevel` 嵌在 `startLevel` 内，实际引擎未调用；这里把同一校验暴露给原生校验器，以落实恰好一个出口的规则。Three Keys 不再由桥接代码销毁传送门。Soccer 不再另设必须进球的出口拦截。
- 模拟时钟在思考期间暂停，Labryinth 每条控制推进 45 ms，Soccer 25 ms；两者 `W` 只推进时钟。其他房间使用原生回合，新增计时器每次控制推进 25 ms。固定种子，提交后重新建立同一关的初态。指令与实时观测见各任务 `instruction.md`。
- 原生存活离场即 100，不要求经过预设路线。Crisp’s Contest 的黄钥匙、Algorithm 分别记 33、34；机器人关的钥匙离开棋盘、进入库存分别记 33、34。其余关按三个里程碑给 25、50、75：Three Keys 为持有不同钥匙数量，Pointers 为新增房间数，Lasers 为 x+y 达到 19/37/55，Trapped 为 x 达到 16/26/40，Labryinth 为东区/黄钥匙/蓝钥匙，Soccer 为电话/球进入纵深/进球。只在存活的控制后采样。提交或执行失败为零。奖励为分数变化；独立验分器核对封存的命令数、里程碑和结局，不执行参赛代码。

## 来源

- 上游为 Alex Nisnevich 和 Greg Shuflin 的 [Untrusted，固定提交 `ab4a8ed`](https://github.com/AlexNisnevich/untrusted/tree/ab4a8ed28058a3f4b53cc48972b756ef9c97e862)，按 [上游许可](https://github.com/AlexNisnevich/untrusted/tree/ab4a8ed28058a3f4b53cc48972b756ef9c97e862#license) 使用（CC BY-NC-SA 3.0；商业使用另行取得许可）。公开仓库不复制上游源码、音乐或解答；模拟器构建从校验 SHA-256 的上游归档提取引擎、库和选定关卡。

## 旧版参数编辑的历史校准（不可与 v3 比较）

v2.0.0 的四关 Harbor 0.23.0 Oracle 及容器回归均通过。参考程序分别用 Three Keys 21、Crisp’s Contest 53、Pointers 21、Lasers 77 条命令完成，四关均为 100 分，录像均可解码。

Codex 0.167.1 + DeepSeek Flash high 每关实测 4 局，16 局均有效：

| 任务 | 四局分数 | 均分 | 原生通关 | 难度门槛 |
|---|---|---:|---:|---|
| Three Keys | 100 / 100 / 100 / 100 | 100 | 4/4 | 未达标（目标 `30 < 均分 < 60`） |
| Crisp’s Contest | 50 / 50 / 100 / 50 | 62.5 | 1/4 | 未达标（目标 `均分 < 30`） |
| Pointers | 100 / 100 / 100 / 100 | 100 | 4/4 | 未达标（目标 `均分 < 30`） |
| Lasers | 100 / 100 / 100 / 100 | 100 | 4/4 | 未达标（目标 `均分 < 30`） |

Crisp’s Contest 未通关的三局都拿到了 Algorithm。它的关卡、提示、计分和限额没有改变；历史四局均分 22.5，这一批四局均分 62.5，不能用单批小样本确认难度。v2.0.0 仍是 development 套件，不因模型结果改评分或缩短预算。

### `untrusted-dynamic` v1.0.0

Harbor 0.23.0 Oracle 三关均得 100 分：Trapped 38 条命令、Labryinth 176 条、Soccer 250 条。Codex 0.167.1 + DeepSeek Flash high 每关完成 4 局有效实测，独立于其他套件报告：

| 任务 | 四局分数 | 均分 | 原生通关 | 难度门槛 |
|---|---|---:|---:|---|
| Trapped | 0 / 0 / 0 / 100 | 25 | 1/4 | 未达标，低于入门目标 `30 < 均分 < 60` |
| Labryinth | 20 / 100 / 0 / 0 | 30 | 1/4 | 未达标，困难目标为 `均分 < 30` |
| Soccer | 100 / 40 / 100 / 20 | 65 | 2/4 | 未达标，高于困难目标 `均分 < 30` |

另有两局因 Docker 停止、verifier 未产生成绩而作废，两局均已补跑；无效局不计分。12 段有效模型录像和 3 段 Oracle 录像均可解码。三关仍保留为 development 任务，不按本批结果修改评分或缩短预算。

### 历史 v1.0.1

Harbor 0.23.0 Oracle 三关均得 100 分。另用 Codex 0.167.1、DeepSeek Flash high 每关实测 4 局，12 局均有效：

| 任务 | 四局分数 | 均分 | 原生通关 | 难度门槛 |
|---|---|---:|---:|---|
| Robot Navigation | 100 / 100 / 100 / 100 | 100 | 4/4 | 未达标（目标 `30 < 均分 < 60`） |
| Robot Maze | 100 / 100 / 100 / 100 | 100 | 4/4 | 未达标（目标 `均分 < 30`） |
| Crisp’s Contest | 0 / 20 / 50 / 20 | 22.5 | 0/4 | 达标（目标 `均分 < 30`） |

两关机器人的路线可直接由公开棋盘做路径搜索。Crisp’s Contest 四局均正常结束而未通关，其中一局拿到 Algorithm。当前保留 development 套件，不视为完成正式难度校准；未按实测结果改评分或缩短预算。

可选 `--plugin untrusted_spectator:GameSpectator` 使用公共 PNG 观战插件，将可信模拟器的末帧写到作业目录 `live/<trial>.png`。
