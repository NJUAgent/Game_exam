# Colt Express

`duel`、`heist`、`crowded-train` 分别安排 2、4、6 位玩家。人数改变车厢数量、行动队列长度及争夺同一车厢战利品的机会。`heist` 使用每位对手 768 次搜索迭代，`crowded-train` 使用五位每次搜索 512 次的对手。

输入是受评席位手牌、火车位置、公开战利品类型、可见编排队列、当前轮时序和合法动作。输出是编排行动、抽牌或执行阶段的合法动作 ID。原生引擎执行队列、处理每轮事件，并在第五轮后结算。

`round_event` 使用当前公开回合牌的名称，没有事件时为字符串 `None`。固定源码中 `RoundCardBraking.toString()` 返回空值，故取牌名。`EndCardMarshallsRevenge.execute()` 实际选择价值最高的钱袋，和上游提示文字相反；题面依据实际执行规则。原生破同分值是手牌及牌堆中子弹牌总数的相反数。

共用版本、评分、网络限制和观战方法见 [TabletopGames](../tabletopgames/README.md)。规则与合法动作见各任务说明。 [冻结任务](../../tasks/colt-express/)
