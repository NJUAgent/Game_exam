# Hallucinating Splines 慢放录像

按仓库正常流程启动新的 hsplines 标准任务。每关的 sim 在 Harbor 收集时自动生成慢放录像，使用本次已封存的轨迹。无需再次运行 Agent，也无需单独开启报告插件。旧的冻结任务副本仍使用原有收集流程。

~~~bash
harbor run --game-suite hsplines --standard -c configs/harbor/oracle.json \
  --plugin game_harbor:GameRecords --job-name hs-demo
find jobs/hs-demo -name replay.slow.mp4
~~~

## 查看与展示

在每个 trial 的 `artifacts/data/` 中查看以下文件。

| 文件 | 用途 |
|---|---|
| `replay.mp4`、`recording.json` | 原有实录和录制状态 |
| `demo/replay.slow.mp4` | 1920 × 1080、H.264、无音轨，中文信息栏，每条指令停留 3 至 6 秒 |
| `demo/poster.png` | 终局封面，包括未完成或破产状态 |
| `demo/demo.json` | 渲染状态、关卡、结束原因、时长和逐步时间索引 |

维护展示页时，读取 `demo.json` 并检查 `status == "ok"`，用同目录下的 `video`、`poster` 文件名加载资源。可用 `timeline[].start_s` 在视频中跳转。第 0 项是初始观察，其后每项对应一条被服务端接受的命令。原始命令保存在 `command`，批量操作保留全部子项。拒绝的请求不会推进步数。地图标出本步施工，坐标表区分成功、失败和跳过。施工分散时会显示全城。

`year` 和 `month` 是画面中的日历，月份按 1 到 12 显示。`elapsed_months` 是实际模拟月数。`population`、`funds` 和 `city_score` 为执行后的原生值。视频播放秒数与 Agent 的墙钟用时相互独立。渲染成功只说明录像可用，排名仍以 verifier 和双榜脚本为准。

录像在 sim 中生成，Agent 无法读取。每次评测的模型身份以 Harbor 的锁定配置为准。请在发布前检查演示授权与内容。索引包含具体策略，保留题目的参考解和评测轨迹在受控范围内。网站单独维护，此流程不会自动上传任何文件。

## 运行边界与排查

- 先按原协议封存终局、轨迹和原片，再用隔离的新引擎核对实例绑定、初始状态、逐步指纹、奖励和终局指标。任务超时、没有操作、命令耗尽或破产也可生成录像，只要可信轨迹完整。
- 渲染限时 540 秒，包含封存等待的 sim 收集钩子上限 600 秒。Agent 原有 1200 秒预算不变。慢放是附加产物，失败时检查 `demo/demo.json` 的错误和 Harbor 收集日志。缺少可信终局仍按原协议处理。
- 字体由构建阶段下载并校验 Debian Bookworm 的文泉驿正黑和 DejaVu Core 包。版权声明随字体保留在 sim 的 `/opt/hsplines/fonts/usr/share/doc/`。运行期无需联网获取字体。初次构建需要访问 deb.debian.org。
- 请保留与评测匹配的 sim 镜像。若需为已归档的可信轨迹补录，可在同版本 sim 中只读挂载原始 data 目录和冻结实例，把输出写到新的独立目录。以下变量分别指定绝对路径和匹配的镜像引用。

~~~bash
docker run --rm --network none \
  -v "$DATA:/evidence:ro" -v "$INSTANCE:/input/instance.json:ro" -v "$OUT:/export" \
  "$SIM_IMAGE" python3 /srv/demo.py --data /evidence \
  --instance /input/instance.json --output /export/demo
~~~

此操作只生成派生文件。不要用录像替换原始证据，也不要将不同冻结摘要的成绩合并排名。
