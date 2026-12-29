# TabletopGames

| 套件 | 任务族 | 玩家数 | 每名对手的 MCTS 迭代数 |
|---|---|---|---|
| `sushi-go` | `duel` · `draft` · `full-table` | 2 / 3 / 5 | 128 / 384 / 768 |
| `colt-express` | `duel` · `heist` · `crowded-train` | 2 / 4 / 6 | 96 / 768 / 512 |
| `lawn-and-order` | `duel` · `neighborhood` · `full-committee` | 2 / 4 / 6 | 128 / 384 / 768 |

三个 benchmark 独立注册。`tabletopgames` v0.4.0 包含 `sushi-go` v0.2.0、`colt-express` v0.3.0 和 `lawn-and-order` v0.3.0。每款游戏三档的受评席位依次为 0、1、2。开局种子为 41，例外为 `full-table` 的 42 和 `full-committee` 的 45。Lawn and Order 每局 1,800 秒，另外两款各 600 秒。Sushi Go! 和 Lawn and Order 每局最多接受 160 次决策，Colt Express 为 250 次。

```bash
harbor run --game-suite tabletopgames --standard --list
harbor run --game-suite tabletopgames --standard -c configs/harbor/oracle.json \
  --plugin game_harbor:GameRecords --plugin tag_spectator:GameSpectator \
  --job-name tabletopgames-oracle
```

Harbor 0.31.0 使用 `coding` 题面。源任务声明 `public`，游戏入口默认按 `restricted` 装配独立副本：Oracle 只访问内部 `sim`，编码 Agent 另可访问获准的模型端点。模拟器通过 `server.pid` 健康检查后再启动主容器和会话监控；按标准钩子收集监控、停止 Agent、通知模拟器封存。客户端剩余时间已受会话截止时间限制。

## 原生引擎与观测

Java 21 执行 TAG 的 `Game.run()`。原生引擎负责发牌、对手和并行行动、游戏状态推进以及胜负结算。评估席位通过 Java 私有管道等待一个动作，Python adapter 从当前原生合法动作列表接受字符串 ID。每次调用推进至下一次评估席位的决策点或原生终局。启动时固定 TAG 对局和隐藏信息重采样的种子，每位对手使用独立种子和固定迭代数的原生 Information Set MCTS，搜索 rollout 限制为 40。

`tag-seat-v2` 是原生席位可见状态的结构化投影。Colt Express 将原生牌堆反序为执行顺序，按席位屏蔽未知卡和重采样的战利品价值，提供本轮公开事件和一致的回合枚举，计入 Ghost 的特殊隐藏。Lawn and Order 只传递可读的内幕线索。完整历史、未来牌序和其他席位未揭示的选择留在可信模拟器内。`initial_state_sha256` 绑定初始可见状态，实例摘要另行绑定种子与参数。动态合法列表只支持逐决策的客户端调用，不能用于固定枚举的直连 Agent。

非终局回报为 0，原生终局当步为 `+1 / 0 / −1`。保留二值 `win`、各席位原生分数和结果、轮次与 tick。`normalized_score = 100 × win` 是主指标：只有 `WIN_GAME` 得 100 分，平局、负局和有效未完成局得 0 分。验分时另用封存的破同分值或三条轨道分数核对名次。`GameRecords` 对每款游戏独立计算 `family_macro`，每族等权，只有完整套件结果才可作该套件成绩。固定席位、固定对手的三档成绩不代表 TAG 官方排行。

## 引擎来源与可视化

模拟器构建下载经过 SHA-256 校验的 TAG 源码归档，固定上游提交 `d2d644844e130574863af466473e6a93d52530c3`。镜像保留上游 MIT 许可证。游戏与图像由该固定源码提供。 [上游源码与许可证](https://github.com/GAIGResearch/TabletopGames/tree/d2d644844e130574863af466473e6a93d52530c3)

隔离模拟器使用 TAG 自带 Swing 界面，从评估席位视角记录画面。每次评估席位决策时拍摄一帧，终局追加一帧。录像使用固定画面尺寸，TAG 界面通知通过其非阻塞消息接口处理。`replay.mp4` 和 `replay.last.png` 随可信游戏记录收集，`GameSpectator` 额外导出 `live/<trial>.png`。渲染失败写入 `recording.json` 的 `render_error`，不改变游戏结果。Agent 通过文本客户端操作。

## 本地验证与难度试测

新版使用 `game-files` 0.7.3 和 `tabletopgames-files` 1.1.0。原生回归步骤见[测试说明](../../tests/envs/README.md)。固定环境中九局参考动作均获得原生胜利。下表给出按上方任务族顺序的决策数和受评席位原生分，供重放核对。新版已重新冻结题面、观测及评分，未重新调用模型校准。

| 游戏 | 参考决策数 | 受评席位原生分 |
|---|---|---|
| Sushi Go! | 27 / 24 / 18 | 64 / 45 / 40 |
| Colt Express | 23 / 24 / 20 | 2950 / 1000 / 3000 |
| Lawn and Order | 67 / 58 / 50 | 31 / 34 / 35 |

Harbor 0.31.0 受限网络单局检查使用 `colt-express-heist-i02-standard`。席位 1 和 2 同得 1,000 分，子弹数分别为 2 和 6，原生判定席位 1 获胜。独立验分得到 100 分；24 次决策对应 25 帧，录像完整解码，观战末帧与收集的 PNG 一致。这是单局验收，不是全套件 Harbor 成绩。

以下均为 **旧版 `tag-seat-v1`** 记录，不计入新版成绩：Harbor oracle 在九个任务均达到原生胜利，九段 MP4 通过完整解码。三个 `duel` 的 `nop` 对照均得到有效 0 分。

接入试跑中，`deepseek-flash` high 使用 600 秒预算，每档各跑一局，共 0 胜。Sushi Go! 和 Colt Express 的六局均在原生终局落败。Lawn and Order 三局分别在提交 51、54、70 步后触发 Harbor 截止时间。Colt Express 的旧 `heist-i01` 配置四局全胜，`heist-i02` 将每位对手的搜索次数由 256 提高至 768，试跑一局落败。每档一局的样本量有限，无法稳定估计胜率。
