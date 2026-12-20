# OpenTTD-Bench

`openttd-exam` v2.0.0 有 13 个题位。O1 的三次试验使用相同的客运地图（seed 101），启动时核对固定的城镇指纹。O2 和 O3 按原来 100 张校准地图的距离分位数各选五张，题单中保存了原勘测结果，启动时逐张核对勘测得到的指纹。`server.py` 负责正式对局与终局快照，下方 CLI 用于上游连通性验收。

接入的是 [Sophia Xu 的多席 OpenTTD-Bench `866ac76`](https://github.com/thesophiaxu/openttd-bench/tree/866ac7696a138ee242891e9659b4bb49318902a2)。上游代码使用 CC0，OpenTTD、音画资产和内置 AI 各有独立许可。原版 `image/fetch_content.py` 校验 OpenTTD 15.3、OpenGFX、OpenSFX 与 RailwAI 下载的 SHA256。

`adapter.py` 从指定的上游原生场景和 seed 调用 `build_server_payload` 与 `build_client_payload`。输出分为 `server/`、`public/client/` 和每席独立的 `seat-N.token`。服务器沿用上游 `image/init_game.py`、GameScript、公司权限、场景时钟和终局。Agent 只使用上游公开 Python 客户端 `openttd_client.Game` 或 `ottd`，仅获取本席 token。正式考试使用服务端可信终局、上游原生 grader 和相应场景的评分定义。

从固定 checkout 用其锁文件执行 `uv sync --frozen`。使用该虚拟环境的 Python 调用：

```bash
python game_first_exam/benchmarks/openttd_bench/adapter.py \
  --source "$openttd_source" --scenario sandbox_smoke --seed 101 --output "$openttd_run"
docker build -f "$openttd_source/image/Dockerfile" -t game-exam-openttd "$openttd_source"
```

`sandbox_smoke` 是上游自带的连通性场景。准备操作只生成原生载荷，无模型调用或云端开销。以下本地探针启动原版服务器，随后用只有第一席凭据的独立容器查询原生游戏。先把 `openttd_run` 设为本次载荷目录的绝对路径。选用未被占用的容器和网络名。

```bash
docker network create --internal game-exam-openttd-smoke
docker run -d --name openttd-smoke --network game-exam-openttd-smoke \
  --mount "type=bind,source=$openttd_run/server,target=/trial,readonly" \
  --mount "type=bind,source=$openttd_run/server/schema.json,target=/opt/openttd/schema.json,readonly" \
  game-exam-openttd python /opt/openttd/init_game.py \
    --root /opt/openttd --world /trial/world.json --seats /trial/seats.json
docker logs -f openttd-smoke
```

日志出现上游的 `boot complete` 后，在另一个终端执行。探针应报告第一席的公司和至多两个原生城镇。查询完成后清理这次启动的容器和网络。

```bash
openttd_port=$(python -c 'import json,sys; print(json.load(open(sys.argv[1]))["ports"]["api"])' "$openttd_run/server/world.json")
docker run --rm --network game-exam-openttd-smoke \
  --mount "type=bind,source=$openttd_run/public/client,target=/client,readonly" \
  --mount "type=bind,source=$openttd_run/seat-1.token,target=/run/openttd-seat-token,readonly" \
  -e PYTHONPATH=/client -e "OPENTTD_API_URL=http://openttd-smoke:$openttd_port" \
  game-exam-openttd sh -ec '
    export OPENTTD_API_TOKEN="$(cat /run/openttd-seat-token)"
    python -m openttd_client state
    python -m openttd_client inspect towns --limit 2
  '
docker rm -f openttd-smoke
docker network rm game-exam-openttd-smoke
```

原版 `/opt/openttd/install` 内的已校验引擎与资产留在镜像。正式对局分隔 Agent、server 和 verifier，按场景原有的暂停屏障或实时时钟运行。Prime 多 VM 跑法见上游 README。

## 标准模式考试

[openttd-exam](../../../configs/game_suites/openttd-exam.toml) 使用项目统一入口。列题和静态检查无需引擎或地图下载。

~~~bash
harbor run --game-suite openttd-exam --standard --list
python game_first_exam/tests/test_openttd_bench_exam.py
~~~

首次执行前，按以下命令构建固定的原生引擎和记录依赖。已安装对应镜像的主机可直接运行。

~~~bash
commit=866ac7696a138ee242891e9659b4bb49318902a2
upstream="https://github.com/thesophiaxu/openttd-bench.git#$commit"
base=game_first_exam/benchmarks/openttd_bench
docker build -f image/Dockerfile -t "game-exam-openttd:$commit-engine" "$upstream"
docker build --build-context "upstream=$upstream" --build-arg "ENGINE=game-exam-openttd:$commit-engine" -t "game-exam-openttd:$commit" -f "$base/Dockerfile.runtime" "$base"
docker build -f game_first_exam/tests/envs/common.Dockerfile -t game-exam-common-tests:local .
~~~

运行一局不调用模型的连通性检查。原生探针只观察公司和城镇，随后在同一场景自动推进至终局。每次采用新作业名。

~~~bash
harbor run --game-suite openttd-exam --standard -i openttd-bench-o1-i01-standard -c configs/harbor/oracle.json --plugin game_harbor:GameRecords --jobs-dir "$PWD/jobs" --job-name rail-probe
~~~

正式考试将调用模型。每题一次，保留作业和准备目录以便核验原始锁及题目摘要。

~~~bash
harbor run --game-suite openttd-exam --standard -k 1 -c configs/harbor/codex-deepseek.json --plugin game_harbor:GameRecords --jobs-dir "$PWD/jobs" --job-name rail-r1
python game_first_exam/benchmarks/openttd_bench/score_exam.py jobs/rail-r1
~~~

### 试卷与分数

| 分组 | 独立局数 | 每局操作时间 | 终局 | 权重 |
|---|---:|---:|---|---:|
| O1 客运 | 3 | 1,200 秒 | 1952 年初 | 10% |
| O2 近城竞争 | 5 | 2,400 秒 | 1960 年初 | 45% |
| O3 远城竞争 | 5 | 2,400 秒 | 1960 年初 | 45% |

- 三组从 1950 年开始，初始现金 200 万，贷款为零，只允许铁路。13 局的操作时间上限合计 7 小时 40 分钟。O1 三个题位都用种子 101，独立开局。其余 10 局各用不同地图。
- O1 按公司累计送达、由目的地接收的旅客数线性给分，3,000 人封顶 100 分。计入所有城镇，盈利不影响得分。
- O2、O3 均面对三家 RailwAI，可经营客运和货运。累计营业利润为运输收入扣除运营费用，建设与购车费用不直接计入该指标。利润在 0 到 300 万之间线性给 0 到 60 分，超出区间时按上下限计算。另按严格击败的对手数乘以 `40 / 3` 给排名分。并列不算击败，亏损也可获排名分。满分要求利润至少 300 万且独居第一。
- `score_exam.py` 按组内均分乘权重求和，最后保留一位小数。每局沿用原生连续得分，满分记为成功。`families` 列出组权重、有效局数、均分与满分率，`questions` 列出每个题位的实测指标、分项、得分与计时。未完成时只统计已有有效局的表现。
- 单套模型作业启用 `GameRecords` 后，`game-report/summary.json` 的 `benchmarks.openttd_bench.exam_score_100` 使用同一个评分入口。普通逐局均值与等权分组均值只供诊断。分批考试按执行顺序将所有作业目录传给 `score_exam.py`。跨版本成绩需分开记录。

### 作废与补跑

只对已作废的题位使用相同配置重新执行一次。原始作业、准备目录和证据均须保留。将原作业、补跑作业按时间顺序一起传入。

~~~bash
python game_first_exam/benchmarks/openttd_bench/score_exam.py jobs/rail-r1 jobs/rail-replacement
~~~

`voids` 保留作废原因，`replacements` 关联补跑和原试验。有效低分、零分和正常超时结算均占用题位。重复有效结果、不同配置或相互冲突的证据会被拒绝。仅有任务锁而缺少试验结果的题位列入 `pending`，待原作业产出结果后再汇总。13 个题位未齐或还有待定记录时，`score_100` 为空。

### 计时与结算

- Harbor 的 `agent_execution` 记录实际操作阶段。安装、作答、结算、验证分别记为 `agent_setup_seconds`、`control_seconds`、`settlement_seconds`、`verifier_seconds`。公共报告中 OpenTTD 的 `elapsed_seconds` 为操作时间。原始 `artifacts/data/final.json` 的同名字段只覆盖一次可信结算，保留其原始含义。
- 在 Codex 或 Claude 的工具终端执行 `ottd-time`，根据当前会话进程的单调启动时间估算剩余秒数。首次启动工具前的模型思考时间已经计入。该估计不含 Harbor 启动客户端的开销，找不到会话进程时返回 `null`。资源监控从环境启动时计时，不能用来判断操作截止时间。超时始终由 Harbor 执行。
- 正式操作使用 `ottd` 和 `openttd_client.Game` 访问 8000 端口的公司接口。8001 端口只提供 `spec` 和 `status`。标准记录的一个步骤代表一次受信结算，建造、查询与等待次数没有额外上限。自动推进至终局期间选手已停止控制。O1 的自动推进与收集上限分别为 1,800 和 2,100 秒。十年竞争局的上限分别为 2,400 和 2,700 秒，涵盖从未主动推进月份的情况。
- 断网验证器依据 `artifacts/evidence/final.json` 重算分数，核对城镇指纹、结算回执、公司账目和标准记录。汇总还核对任务摘要、作业锁、模型、时间配置和验证器输出。录像展示暂停的原生终局地图。若无法导出地图，则显示已验证的铁路经营指标。录像失败不改变成绩。

### 选图

在种子 1001–1100 上，对每张图取所有城镇最近邻曼哈顿距离的中位数，再按 100 张图的上下四分位数划分近城和远城。从 2001 起依次取两组各前五张。O2 和 O3 表示城镇间距分组，未假设远城货运更难。题单固定种子和城镇指纹，启动时逐局核对。运行 `python game_first_exam/benchmarks/openttd_bench/check_survey.py` 可复核筛选结果，首次复核需多次启动本地引擎。正常列题和考试使用已冻结的地图。
