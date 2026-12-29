# Tessel

Tessel 是单人拼贴游戏。旋转并放置三张可见拼片之一，使相接边颜色一致，并尽量闭合同色区域。

接入使用 Gijs van Tulder 的 [Tessel 1.0.24 固定源码](https://github.com/gvtulder/tessel/tree/c72b1f879a1861ce427b369f9bcffc69c091f137)（GPL-3.0-or-later）。原生引擎负责牌序、拼贴几何、颜色匹配、换牌和计分。Game Exam 固定 seed 并限制命令数。

| `--family` | 原生拼贴 | 颜色 | Seed | 可放置拼片 |
|---|---|---:|---:|---:|
| `square-regions` | 方形，四边 | 4 | 103 | 69 |
| `hexagon-regions` | 六角形，六边 | 5 | 211 | 81 |
| `penrose-regions` | Penrose P3，两类菱形 | 3 | 331 | 80 |

三种配置统一为 1,200 秒、100 条命令、一次尝试，无重置、撤销或追加拼片。`PLACE` 向原生候选轮廓放置某个可见拼片，`CYCLE` 按原版将可见拼片移至牌堆尾部。程序只看到已放拼片、几何候选轮廓和三张可见拼片，没有合法动作提示或未来牌序。运行时按所选配置装配受限网络。

同色区域闭合后，按涉及的不同拼片数记分，至少四张时翻倍。主指标 `native_points` 直接记录终局原生累计分，不归一化、不设满分或达标线。每步 reward 是新增原生分；提前结束也按已有分数结算。`deck_exhausted` 只标记是否用完拼片，不代表分数达标。比较模型时按同一任务分别报告原生分。

```sh
harbor run --game-suite tessel --standard --list
harbor run --game-suite tessel --standard -c configs/harbor/oracle.json \
  --plugin game_harbor:GameRecords --job-name tessel-oracle
harbor run --game-suite tessel --standard -c /path/to/model-profile.json \
  --plugin game_harbor:GameRecords --job-name tessel-model
```

模拟器从校验 SHA-256 的上游归档构建，使用 Node 24.24.0 和上游 npm 锁文件；编译不执行 npm 生命周期脚本。纯标签用未翻译的 Lingui 描述符替代，不影响原生规则。上游游戏与 GPL 许可证留在模拟器构建侧，agent 仅持有通用客户端。Harbor 收集的 `artifacts/data/replay.html` 使用原版 SVG 拼片渲染器，可离线播放和逐步拖动；回放不参与评分。

自 v1.3.0 起直接报告原生分；不与此前按参考分缩放的试验混报。v1.3.1 只修正回放中可见拼片的绘制尺寸，不改变玩法或评分。

## Harbor 0.31.0

`coding`：按动态候选位置拼片和旋转。使用标准客户端和会话截止时间；默认按运行配置装配受限网络，独立离线验分。不同观测条件分别报告。历史校准数据不作为新版本成绩。

按原生环境分别报告积分，不跨地图平均。耗尽牌堆是结束条件，不表示获胜。隔离验分器从冻结设置重放完整命令并核对末分和余牌。
