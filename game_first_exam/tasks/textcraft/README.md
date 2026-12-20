# TextCraft

玩家在战争迷雾下采集资源、建设基地、调度单位，目标是摧毁对方指挥中心。Coding agent 在 Harbor standard 模式中编写程序，通过 GameClient 读取原生文字观测并提交 JSON 指令。每次调用 step，双方同时推进一回合。正式对局不可重置。

| Exam | i01 · Simple | i02 · Bottleneck | 对手 |
|---|---:|---:|---|
| rush | 86 步胜 | 101 步胜 | 前期快速施压，考查应对早期进攻的能力 |
| defensive | 108 步胜 | 131 步胜 | 侧重防守，考查资源积累和突破时机 |

表中步数来自固定的 oracle 回归测试。每局上限 500 步，墙钟时间 600 秒，胜得 1 分，平局、失败或未完成得 0 分。先在每个 Exam 内对两张地图取平均，再对两个 Exam 等权平均。两个对手代表不同打法，难度顺序尚未通过模型实测。

## 同一开局的两种结果

[Bottleneck 胜局 · 101 步](../../../docs/demos/textcraft/bottleneck-win.mp4) · [Bottleneck 败局 · 119 步](../../../docs/demos/textcraft/bottleneck-loss.mp4)

青色为玩家，橙色为 Rush 对手。大方框是指挥中心，黄色菱形是资源点。右侧显示双方基地生命、单位数量和资源。录像使用全图视角，正式玩家只收到己方视野内的文字和游戏提供的历史记忆。

## 验证

在仓库根目录安装本项目并启动 Docker 后运行以下命令。验证脚本使用 oracle，不调用模型。

```sh
harbor run --game-suite textcraft --standard --list
python game_first_exam/tests/benchmarks/textcraft/verify_harbor.py
```

脚本先从 suite 入口运行四局，再复制 rush-i02 并只替换副本的参考动作，检查败局是否得 0 分。两次运行分别保留原始结果和录像。

[原生引擎、对手和参考动作说明](../../benchmarks/textcraft/README.md)
