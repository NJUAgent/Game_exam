# Gym Sailing

Gym Sailing 是单人帆船控制环境。船舵通过船速改变转向，操作者需要根据航向、角速度和浮标方位控制航线，在固定风场中逆风航行。三个 standard 任务保留原生动力学、奖励和终局。

| `--family` | 场景 | 舵 | Seed | 单局动作上限 |
|---|---|---|---:|---:|
| `beam-start` | 船头相对迎风方向约 70°，需逆风接近浮标 | 连续 | 33 | 1130 |
| `downwind-turn` | 船头几乎朝向正顺风，需掉头并在预算内换舷 | 连续 | 21 | 980 |
| `discrete-tack` | 船头几乎正迎风，需从低速倒漂中恢复，再使用三档舵换舷 | 离散 | 12 | 1140 |

各档墙钟预算均为 600 秒，每个动作推进 0.1 模拟秒。单局不可重试。原生判定在距浮标小于 2.1 m 时判为到达，距离达到 50 m 时判为离开航区。各档动作上限由公共服务执行，原生 3000 步截断仍保留在模拟器内。

v2.0.0 主分按终局距离线性计分：`100 × max(0, 初始距离 − 终局距离) / (初始距离 − 2.1)`，原生到达为 100，其余保留六位小数且上限 99.999999。验分按原生八范数变化、每步成本和终局奖惩重算累计回报。连续舵与离散舵分榜。

```bash
harbor run --game-suite gym-sailing --standard --list
harbor run --game-suite gym-sailing --standard -c configs/harbor/oracle.json \
  --plugin game_harbor:GameRecords \
  --job-name gym-sailing-oracle
harbor run --game-suite gym-sailing --standard -c configs/harbor/codex-deepseek.json \
  -n 4 -k 4 --job-name gym-sailing-calibration
```

## 原生兼容性与回放

- 模拟器使用 PyPI 的 Gym Sailing 0.2.1 wheel，校验 SHA-256 并保留其中的 MIT 许可和绘图素材。[上游源码](https://github.com/Gabo-Tor/gym-sailing/tree/v0.2.1)
- 上游先消耗 Gymnasium RNG 和 NumPy 全局 RNG，再调用 `super().reset(seed=seed)`。适配器在 reset 前播种两路，并在 reset 后恢复 NumPy 的进程全局状态。各任务选用不同的原生初态，不覆写风场、浮标或船只参数。
- 连续舵以十进制字符串传输，离散舵的字符串 `"-1"`、`"0"`、`"1"` 映射到原生动作索引 `0`、`1`、`2`。公开观测仅包含五个原生数值。`bearing_to_target` 与 `heading` 都相对迎风方向，距目标字段为实际距离的 `2/50`，以源码为准。
- 开局、每 10 个动作、原生终局和公开步数上限时采样原生 Pygame 画面，用公共录像器生成 `artifacts/data/replay.mp4`。可用 `GameSpectator` 输出最新原生画面至 `live/<trial>.png`。原生 renderer 的关闭方法会退出进程，适配器直接释放 Pygame。

## Harbor 0.31.0

`coding`：连续舵需数值控制，离散舵同样使用五维航行观测，未绑定直连题面。使用标准客户端和会话截止时间；默认按运行配置装配受限网络，独立离线验分。不同观测条件分别报告。历史校准数据不作为新版本成绩。

可选 `--plugin gym_sailing_spectator:GameSpectator` 使用公共 PNG 观战插件，将可信模拟器的末帧写到作业目录 `live/<trial>.png`。
