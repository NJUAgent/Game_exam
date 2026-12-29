# Perigee

Perigee 是单人重力弹弓解谜游戏。静止的行星持续吸引探针。玩家设定初速度，探针靠惯性与重力飞向目标。原版每天轮换一张关卡，提供一段瞄准预览，抵达目标后展示发射次数和本关 par。

| `--family` | 原版关卡 | 行星 | 初速上限 | 预览坐标间隔 | 原版 par |
|---|---|---:|---:|---:|---:|
| `single-slingshot` | Single Slingshot | 2 | 131 | 2 | 2 |
| `twin-well-balance` | Twin Well Balance | 2 | 116.4 | 6 | 2 |
| `threading-pass` | Threading Pass | 3 | 91 | 8 | 3 |

三关统一使用 1,200 秒墙钟预算、32 次 `PREVIEW` 和 1 次 `LAUNCH`。发射后无重试，合法格式的命令共限 33 条，包括超速或预览用尽后的命令。实际飞行返回最近距离、结束原因和采样轨迹。

主指标 `proximity_score` 为 0–100 分。命中得 100 分，未发射得 0 分。未命中时，以目标半径 `R` 和本次飞行所有物理子步中的最近中心距 `d` 计算 `floor(100 × (3R − d) / (2R))`，裁剪到 0–99 分。距离达到两个目标半径时得 50 分，三个目标半径及以外得 0 分。Harbor 的 `primary_score` 记录百分制分数，`success` 记录是否实际命中。

```bash
harbor run --game-suite perigee --standard --list
harbor run --game-suite perigee --standard -c configs/harbor/oracle.json \
  --plugin game_harbor:GameRecords --job-name perigee-oracle
harbor run --game-suite perigee --standard -c configs/harbor/codex-deepseek.json \
  --plugin game_harbor:GameRecords --job-name perigee-calibration
```

## 原生兼容性与回放

- 模拟器使用 Node 22.23.2 和 Perigee 0.1.0 固定提交的原版布局、速度 Verlet 步进器和终止判定。每秒固定推进 360 个子步，沿用原版顺序检查命中、碰撞和出界。归档由 SHA-256 校验，保留上游 MIT 许可证。[上游源码](https://github.com/ctkrug/perigee/tree/abfb5f5331faa66c83579ab3d7b75126ba440518)
- Game Exam 固定关卡，用向量命令替代指针拖动，并公开画面中的行星位置和半径。预览使用原版 `predict()`，最多推进 400 子步，每 30 步及末步采样并按表中的间隔取整。实际飞行同样每 30 步及末步采样，坐标保留原始精度。
- 正式发射后，命中、碰撞、出界或达到 7,200 子步（20 个模拟秒，`Flight limit`）均结束本局。超速的 `LAUNCH` 只消耗一条命令，不启动飞行。运行时按所选配置装配受限网络。
- Harbor 收集试次的 `artifacts/data/replay.html`，可离线回放唯一一次飞行。未发射的试次保留结果与事件记录。

## 接入验证

v2.1.0 的原生引擎回归覆盖三关参考命中、近失给分、单发终止和回放。新版本以 DeepSeek Flash high 的平均百分制分数校准，入门关目标为高于 30 分且低于 60 分，另两关目标为低于 30 分，同时报告命中率。Harbor job 仍固定为单 agent、单 attempt、无自动 retry。

历史 v1.4.0 套件采用单次发射和二值计分。v2.0.0 曾允许最多五次发射，校准结果保留在接入报告中；v2.1.0 恢复单次发射，以避免失败后的试错掩盖首发规划能力。

## Harbor 0.31.0

`coding`：模拟重力轨迹并提交二维速度。使用标准客户端和会话截止时间；默认按运行配置装配受限网络，独立离线验分。不同观测条件分别报告。历史校准数据不作为新版本成绩。
