# Conquest 离线回放

## 在哪里查看

运行双 Agent 入口，将两份配置按 A、B 顺序传入。每位 Agent 独立开发和练习 1800 秒，封存后自动进行正式对战。下面的示例使用两份参考配置。

    python scripts/conquest_pair.py /path/to/new-run configs/harbor/oracle.json configs/harbor/oracle.json

正式赛在 5 个种子下交换座位，共 10 局。加 --smoke 时共 2 局。将输出目录下的 match/report/replay.html 单独复制到电脑即可离线观看。replay.mp4 仅展示第一局。正式胜率和比赛胜方见 match/report/report.json。

如果已有两份同版本同赛制、通过受限网络和 coding 入口生成的 Harbor 0.31.0 提交，可以直接配对。请保留原始 Job、准备好的任务副本、GameRecords 报告和两次验分共用的本地镜像。

    python scripts/conquest_match.py /path/to/match /path/to/trial-A /path/to/trial-B
    python scripts/conquest_match.py --verify /path/to/match

单个 Harbor 任务只负责封存，submission_present 只表示是否收到合格文件。缺少任一提交时没有正式对局或回放。

## 读图与操作

区域卡片上方的 #01 至 #42 是引擎编号，下方是驻军。红色对应 PLR1，蓝色对应 PLR2。以每局顶部两侧的选手名称为准，换边时颜色也会变化。分区内的实线和跨分区的虚线都代表双向相邻，图顶端的虚线连接 #01 和 #30。悬停查看直接邻居。完整控制分区可获得标示的增援。

- 顶部切换对局。超过 10 局时使用下拉菜单。「赛果与说明」中点回合数可跳至该局的最后一回合。
- 空格切换播放和暂停，左右方向键单步，上下方向键跳回合，Home 和 End 跳至开局和终局。可拖动时间轴或选择战报中的记录。
- 在地址末尾附加井号、局号、连字符、回合数，例如 replay.html#2-15 可从第 2 局第 15 回合之前开始播放。
- 步骤包含引擎记录的未执行指令。没有动作的回合会单独显示，便于定位平局和弃权。终局区分淘汰、领地、兵力、平局、单方弃权和双方弃权。弃权后引擎仍可能完成对局，最终裁决以 report.json 为准。

## 从已有日志补生成

使用相同引擎版本的代码。在项目根目录运行下列命令。需要 Python 3.12+ 和 JDK 17。输入目录包含 report.json 以及所有 game-NNNN.log.gz。只使用可信评测产物。

    B=game_first_exam/benchmarks/conquest
    classes=$(mktemp -d)
    javac -encoding UTF-8 -d "$classes" "$B/ReplayFrames.java" $(find "$B/native" -name '*.java')
    CONQUEST_CLASSES="$classes" python "$B/replay.py" /path/to/match/report --output /tmp/replay.html

省略 --output 会在输入目录创建或更新 replay.html。此命令不运行选手代码、不调用模型、不重新打分。旧任务的日志可以单独导出。任务摘要改变后，仍需遵守双人比赛对相同任务摘要的要求。

## 生成与校验

- 仅 verifier 加载 replay.py、ReplayFrames.java 和 replay.html.in。正式赛只统计 A、B 的对局。Agent 与练习服务不接收回放。
- replay.py 从双方 setup_map 中读取 42 个区域、82 条连接和 6 个分区，校验压缩日志 SHA-256 与种子。ReplayFrames 调用 RunGame.goReplay 读取已记录的应答，用原生 fullPlayedGame 提取动作后的盘面。导出器核对回合末 update_map、引擎原始胜者、领地和兵力，再把开局和逐步变化打包成单个 HTML。
- 页面仅包含回放所需的席位、选手 ID、种子、对局结果和动作数据。分享前请确认这些内容适合公开。
- 网页导出异常会记录到 replay-error.txt 和标准错误。查看 比赛控制台，检查日志是否齐全、校验是否通过、磁盘是否充足。原有评分流程不读取网页或导出状态。比赛 --verify 保持只读。
