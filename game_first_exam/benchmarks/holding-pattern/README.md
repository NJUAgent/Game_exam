# Holding Pattern

Holding Pattern 是单人 JavaScript 编程游戏：为虚构机场编写 `MyTower`，调度原生航班的起飞、进近、等待和降落。上游玩家可反复试跑，按原生处罚分排名；Game Exam 改为公开原版调度表、每局封存一次控制器后自动执行。

| `--family` | 上游任务 | 抵达／离场 | 场景差异 | 处罚上限 | Oracle 处罚 |
|---|---|---:|---|---:|---:|
| `the-merge` | A3 The Merge（低） | 9／5 | 四条进场流在 FINAL 汇合，抵达时间相近 | 440 | 408 |
| `mixed-traffic` | A2 Mixed Traffic（中） | 5／8 | 单方向抵达与离场共享跑道 | 1400 | 1304 |
| `rush-hour` | A4 Rush Hour（高） | 12／10 | 五条进场流，含与 POLAR 离场路线交叉的 ECHOS 进场 | 750 | 636 |

每档总预算 600 秒，控制器执行上限 10 秒，无重置或重试。v2.1.0 主指标为 `dispatch_score`（0–100），设表中满分处罚上限为 T，原生延误分与燃油分之和为 E：

`100 × (已完成航班数 / 总航班数) × T / max(T, E) × 总航班数 / (总航班数 + 2 × 碰撞次数)`

未提交、无有效原生结果或回调出错的模型试次得 0。原生回报完整保留每次碰撞 1000、每架未完成 2000 的处罚。百分制分别计算完成比例、调度效率和安全系数；一次碰撞按涉及两架飞机折算，重复碰撞累计，不再叠加固定处罚。原 `target_met` 保留为满分标记；按任务族等权平均连续分数。上游只计算原生处罚，归一化规则由 Game Exam 添加。

```sh
harbor run --game-suite holding-pattern --standard --list
harbor run --game-suite holding-pattern --standard -c configs/harbor/oracle.json \
  --plugin game_harbor:GameRecords --job-name holding-pattern-oracle
harbor run --game-suite holding-pattern --standard -c configs/harbor/codex-deepseek.json \
  -n 4 -k 4 --job-name holding-pattern-calibration
```

## 原生兼容性与隔离

- 保留 [Holding Pattern 原生模拟器、关卡、地图和雷达](https://github.com/shawnzam/holding-pattern/tree/f4d864ebfb7a9c9d701466ebdc889a9ebe5f59ad)（Shawn Zamechek，MIT），固定 Node 22.23.2 和上游归档 SHA-256。A4 原生 seed 为 `2771503051`；公共实例登记低 31 位 `624019403`，不改变引擎收到的完整 seed。
- 一次 standard `step` 封存 JavaScript 全文，执行原生每秒 tick 及 `Tower` 回调，直到全部完成或到达上游 overtime（最后航班计划时间后 1200 个模拟秒）。后者在本项目标记为原生截断。没有实时 tick 或额外训练入口。
- 冻结代码在单独的 QuickJS WASM 运行域执行，通过显式的 `world` / `plane` 接口操作 Node 中的原生引擎。共享的是 JSON 数据，不共享原生函数、对象或原型。继续使用原生种子化 `Math.random()`；无真实时间、计时器、网络、文件、模块加载和异步回调；`console` 不输出。模型侧只有公开任务、GameClient 和原版可见的赛程/地图，不提供本地原生引擎、Coach 或参考解。运行时按所选配置装配受限网络。
- 有原生终局时，轨迹回报为原生处罚分的负值。语法错误、非法编码、策略超时均为有效失败；可信进程自身的故障是无效试次。结果由隔离 verifier 从可信计数器独立核对。

## 原版雷达回放

打开 Harbor 试次的 `artifacts/data/replay.html`，无需服务器。页面用上游 `TowerRadar` 播放可信模拟器每五个模拟秒保存的快照，保留首尾帧、碰撞标记及终局处罚；回放不执行参赛代码。无提交或无法解析的提交没有雷达回放。

Harbor 0.23.0 的三档 Oracle 均通过，处罚计数逐字段与直接运行上游引擎一致。三档空控制器均为有效失败。v1.0.1 仅修正雷达绘制参数，不更改任务说明、评分或原生模拟。

## 难度校准

v2.0.0 百分制下，DeepSeek Flash high 每档独立实测 4 局，12 局均有效。根据这批样本，v2.0.1 仅调整套件顺序和难度标注：The Merge（低）43.01 分、Mixed Traffic（中）28.79 分、Rush Hour（高）0.35 分。任务内容、评分、预算及上游编号不变。

### 历史二值评分

首轮使用 Codex 0.167.1、DeepSeek Flash high，各档 4 个有效试次。Mixed Traffic 通过 2/4，Rush Hour 通过 0/4，达到本地难度目标。The Merge 的初版处罚上限 700，首轮通过 2/4，未达到 `<30%` 的目标；v1.1.0 仅将这一关的上限降至 440，并改用原生处罚 408 的参考程序。600 秒写码预算与 10 秒执行预算保持不变。

The Merge 在新任务配置上独立复测 4 局，0 局通过：两局拿到原生处罚 649 和 1457，两局未提交。最终采用的配置分别是 Mixed Traffic 2/4（50%）、The Merge 0/4（0%）、Rush Hour 0/4（0%），样本通过率均低于对应接入阈值。未按时提交是有效的 0 分，不算基础设施故障；这些小样本不是模型能力的总体估计。

## Harbor 0.31.0

`coding`：一次封存 JavaScript 控制器。使用标准客户端和会话截止时间；默认按运行配置装配受限网络，独立离线验分。不同观测条件分别报告。历史校准数据不作为新版本成绩。
