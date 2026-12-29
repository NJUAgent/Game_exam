# Backgammon

`backgammon` 使用经典双陆棋和原生 `winloss_scoring`。`opening`、`classic` 和 `search` 依次控制席位 0、1、0，开局和后续掷骰由冻结种子驱动。双方累计普通回合数超过 500 时终止，双骰额外动作不增加该计数。框架另设 1500 次客户端提交上限。

`0.9.0` 按 OpenSpiel `backgammon.cc` 的互斥编码 `[n==1, n==2, n==3, max(n-3,0)]` 解码搜索局面，每方初始 15 枚。保留种子 97、53、71，重算对手、初始指纹和参考解（33、28、42 次提交）。生成参考解时用已知冻结骰序评估候选及下一次响应；这些信息不提供给 Agent。

OpenSpiel 2.0.2 的 Hyper-backgammon 会在收完 3 枚棋子时终止，但该版本原生 `Returns()` 仍要求收完 15 枚才记胜，因此三个任务都使用经典设置。数据、网络和录像约定见 [OpenSpiel 接入](../open_spiel/README.md)。
