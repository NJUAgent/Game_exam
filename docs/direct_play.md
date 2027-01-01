# 同题切换作答模式

每套试卷的 README 列出可用模式、原生环境依赖、计分细则和正式重复次数。先在仓库根目录列出当前版本已接入的题目。没有专属题面的组合不能运行。

```bash
harbor run --all --standard --for-agent-type direct_llm --list
harbor run --all --standard --for-agent-type direct_vlm --list
```

## 运行和计分

- 原有编程方式沿用各套件的 Harbor 配置和启动器。直接作答使用 [game-llm.json](../configs/harbor/game-llm.json) 或 [game-vlm.json](../configs/harbor/game-vlm.json)，每次返回一条游戏指令。两份示例都使用 `openai/gpt-4.1-mini`，每次最多 2048 个输出 token，请求超时 60 秒。游戏剩余时间和更短的原生截止时间仍然有效。
- 先用套件 README 的 `--show-instruction` 或双席列题命令检查分发。正式运行会产生模型费用，按配置在本机提供 `OPENAI_API_KEY`。双席游戏还需单独配置相似度服务。每次运行使用独立的作业名。
- 同一道题保留实例、种子、原生规则、计分、试卷权重和要求的重复次数。对照时按任务名、种子、轮次和渲染后端配对。程序能批量执行逻辑，直接作答受逐次模型延迟影响。各自的输入信息和操作范围见套件说明。
- 每种模式分别运行原卷的 `score_exam.py`。每次传入同一版、同一模式、同一模型配置和网络条件的作业，保留完整的作业目录和准备副本。禁止跨模式或跨版本补齐缺失的正式轮次。

## 接口与记录

`task.toml` 在 `metadata.agent_instructions.by_type` 中声明候选题面。Harbor 准备副本只保留选定正文和公共规则。需要单独观测的模拟器由准备阶段设置 `GAME_DIRECT_VIEW`。程序和模型都不能通过游戏请求选择其他视图。

直接控制器只加载对应基准的 `direct_player.py` 和通用请求代码。模型看不到操作者的终端、文件或评分器。单行回复解析失败时按该游戏的收卷规则处理，原生无效动作仍由游戏裁定。轨迹保留实际提交、模型回复和用量。封存记录、独立奖励和试卷评分沿用原来的检查，直接作答还要核对控制器、输入类型和从冻结题重建的副本。

```bash
python ci_checks/check-games.py
bash game_first_exam/tests/run.sh common
python -m unittest discover -s game_first_exam/tests -p 'test_direct_*.py'
python game_first_exam/tests/test_game_harbor.py
```

公共测试使用项目的 common 环境。Agent、准备和报告测试使用 Harbor 0.31.0。离线回放验证接口与计分一致性，不能用于报告模型成绩。

## 复核直接作答

评分前从可信代码重新打包控制器，核对模型、输入模式、实际观测与执行记录。直接作答日志、ATIF 和引用的截图在 Harbor 上下文中绑定同一份摘要。普通逐步游戏还逐条比对封存动作和请求编号，自动结算单列。双席游戏按角色核对，铁路以公司命令为单位，实时对局按回调记录。失效的证据不能补齐正式轮次。固定回复和无法匹配的模型可保留原生诊断分，不能作为模型成绩。

公共报告中 recording.status 表示录像文件缺失、容器结构损坏或通过基本结构检查。录像不参与原生评分。结构检查不能替代解码和关键帧核对。
