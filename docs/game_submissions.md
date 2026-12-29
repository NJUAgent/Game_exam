# 文件提交接口

适用于 Agent 在截止前提交代码或设计文件、随后由独立 verifier 运行评分器的任务。[Black Box 冻结入口](../game_first_exam/tasks/blackbox/README.md) 用该接口验收盲编写的 Python 文件，再通过独立的客户端任务执行已核验代码。文件验收分和游戏得分分开记录。

1. 在[注册表](../configs/game_benchmarks.toml)指定 `scripts/benchmark_tools/collected_files.py` 和受信任的 `instance_schema.py`。声明 `PROTOCOL` 为 `game-submission/1.0`，固定原生引擎绑定 `NATIVE_BINDINGS`、允许的指标、观测及 reducer。
2. 按 [submission_config.py](../game_first_exam/runtime/submissions/submission_config.py) 冻结 `game-submission-instance/1.0` 实例、引擎提交、种子及 `submission_files`。提交文件名必须是唯一的简单文件名。开发和评分镜像使用相同的原生代码。
3. 按[题面模板](templates/game-submission/instruction.md.template)说明如何测试和保存文件到 `/app/output/`，分别写明开发时限和游戏时限。配置中依次声明监控封存和主容器停止钩子。Harbor 0.31.0 实际分阶段收集，先执行主容器钩子和收集文件，再封存侧车监控记录。
4. 在专属 `adapter.py` 实现 `evaluate`。独立的 [submission_grade.py](../game_first_exam/runtime/submissions/submission_grade.py) 检查提交文件，在沙箱中执行评分并保存证据。每份提交须为非空普通文件，限制为 1 MiB，拒绝链接。非法提交的分数由可信配置决定，基础设施故障单独记录。

接入时补充原生参考结果、非法提交、超时和隔离测试。公共回归见 [test_game_submissions.py](../game_first_exam/tests/test_game_submissions.py)。
