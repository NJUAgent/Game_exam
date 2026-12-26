"""Static post-race report. Only public race output is needed."""

from collections import Counter
from html import escape
from pathlib import Path
import json
import gzip
import csv


def render(folder):
    folder = Path(folder)

    def read(name):
        return json.loads((folder / (name + ".json")).read_text())

    f, road, racers = read("final"), read("road"), read("roster")["entries"]
    events = read("events")
    colors = ["#ffd156", "#69e5b9", "#e3eeff", "#ff8177"]
    tracks = [[] for _ in racers]
    length = road["length"] * 2
    j = road["fields"].index("progress")
    end = max(f["ticks"] - 181, 1)
    # Upstream lets a finished car coast on autopilot. Keep its events in the
    # forensic stream, but do not attribute later pickups to a submitted driver.
    cutoff = [f["ticks"]] * 4
    for t, i, k, x in events:
        if k == "finish":
            cutoff[i] = t
    for slot, (tick, _) in f["failures"].items():
        cutoff[int(slot)] = tick
    contacts = [0] * 4
    for t, i, k, x in events:
        if k == "contact":
            contacts[i] += int(t <= cutoff[i])
            contacts[x] += int(t <= cutoff[x])
    with gzip.open(folder / "race.jsonl.gz", "rt") as fp:
        for _, frame in map(json.loads, fp):
            t = frame[0]
            if t < 181 or (t % 12 != 1 and t != f["ticks"]):
                continue
            for i, car in enumerate(frame[1]):
                progress = min(1, max(0, car[0][j] / length))
                if car[0][road["fields"].index("finished")]:
                    progress = 1
                tracks[i].append(f"{60 + (t - 181) / end * 895:.2f},{233 - 209 * progress:.2f}")

    def cue(slot, tick):
        return f"demo.html#tick={max(tick, 0)}&amp;seat={slot}"

    def label(i):
        return f'<span style="color:{colors[i]}">●</span> {escape(road["grid"][i])}'

    mode = "道具赛" if road["mode"] == "item" else "竞速赛"
    title = ("11 城" if road["map"] == "city" else "法老金字塔") + " · 四车" + mode
    models = " / ".join(dict.fromkeys(escape(e.get("model") or "测试车手") for e in racers))
    results = []
    statrows = []
    with (folder / "drivers.csv").open("w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(
            "place label slot model effort version seconds progress score get use lock hit block driftStart smallBoost reset contact_samples views decisions driver_wall_s".split()
        )
        for row in sorted(f["results"], key=lambda r: r["place"]):
            i = row["slot"]
            stats = Counter(k for t, s, k, what in events if i == s and t <= cutoff[i])
            info = racers[i]
            value = (
                f"{row['finish_time_s']:.3f} s"
                if row["finished"]
                else {
                    "driver_error": "脚本失败",
                    "no_submission": "未交卷",
                    "wall_timeout": "执行超时",
                }.get(row["end_reason"], f"{row['progress']:.2%}")
            )
            results.append(
                f'<tr><td>{row["place"]}</td><td><a href="{cue(i, 181)}">{label(i)}</a></td>'
                f"<td>{i + 1}</td><td>{value}</td><td>{stats['get']} / {stats['use']}</td>"
                f"<td>{stats['hit']} / {stats['block']}</td><td>{row['score']:.4f}</td></tr>"
            )
            statrows.append(
                f"<tr><td>{label(i)}</td><td>{info.get('version') or '—'}</td>"
                f"<td>{info.get('episodes', '—')}</td><td>{f['decision_count'][i]}</td>"
                f"<td>{f['views'][i]}</td><td>{stats['driftStart']} / {stats['smallBoost']}</td>"
                f"<td>{stats['reset']}</td><td>{contacts[i]}</td></tr>"
            )
            writer.writerow(
                [
                    row["place"],
                    row["name"],
                    i,
                    info.get("model"),
                    info.get("effort"),
                    info.get("version"),
                    row["finish_time_s"],
                    row["progress"],
                    row["score"],
                    *(stats[k] for k in "get use lock hit block driftStart smallBoost reset".split()),
                    contacts[i],
                    f["views"][i],
                    f["decision_count"][i],
                    f["driver_wall_s"][i],
                ]
            )
    grid = []
    for y in (0, 25, 50, 75, 100):
        pos = 233 - 2.09 * y
        grid.append(f'<path d="M60 {pos} H955" stroke="#334155"/><text x="5" y="{pos + 5}">{y}%</text>')
    for index in range(6):
        grid.append(
            f'<text text-anchor="middle" x="{60 + index * 179}" y="260">{end / 60 * index / 5:.1f}s</text>'
        )
    for i, points in enumerate(tracks):
        grid.append(
            f'<polyline fill="none" stroke="{colors[i]}" stroke-width="2.7" points="{" ".join(points)}"/>'
        )
    names = dict(nitro="氮气", shield="护盾", magnet="磁铁", banana="香蕉皮", missile="导弹")
    verbs = dict(
        use="使用",
        lock="被锁定",
        hit="被击中",
        block="格挡",
        lap="首圈完成",
        finish="完赛",
        smallBoost="小喷",
        reset="复位",
        swap="交换道具",
    )
    highlights = []
    for tick, i, key, detail in events:
        if key not in verbs or tick > cutoff[i]:
            continue
        what = " · " + names[detail] if detail in names else ""
        if key == "lock" and type(detail) is int:
            what = " · 来自 " + escape(road["grid"][detail])
        highlights.append(
            f'<a class="event" href="{cue(i, tick - 75)}"><time>{(tick - 181) / 60:.2f}s</time>'
            f"<b>{label(i)}</b> {verbs[key]}{what}</a>"
        )
    (folder / "index.html").write_text(
        """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>"""
        + title
        + """</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#e5ebf7;background:#091321;font:15px/1.65 system-ui,sans-serif;font-variant-numeric:tabular-nums}main{width:min(100% - 36px,1060px);margin:48px auto}
header{display:flex;justify-content:space-between;align-items:center;gap:14px;flex-wrap:wrap;margin-bottom:26px}
small{color:#88f0ce;letter-spacing:1px}h1{font-size:clamp(25px,4vw,42px);margin:3px 0;line-height:1.35}
h2{font-size:19px;margin:32px 0 10px}a{color:#d5fff1;text-underline-offset:4px}a:hover{text-decoration:underline;color:#fff}
nav a,.event{display:inline-block;background:#19354d;padding:11px 15px;border-radius:8px;text-decoration:none}
nav a:first-child{background:#88f0ce;color:#081623;font-weight:750}section,svg{background:#101f33;border:1px solid #283b54;border-radius:12px;overflow:auto}
table{width:100%;border-collapse:collapse;white-space:nowrap;text-align:right}th,td{padding:13px 17px;border-bottom:1px solid #243751}th{font-size:13px;color:#aec2d7}td:first-child,th:first-child{text-align:left}tr:last-child td{border:none}tbody tr:hover{background:#17304d}
p{font-size:14px;color:#aec2d7;margin:8px 0}svg{display:block;width:100%;padding:8px 11px;fill:#9bb5cb;font:14px system-ui}
article{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(308px,100%),1fr));gap:8px;max-height:420px;overflow:auto}
.event{background:#14263a;padding:11px;font-size:14px}.event:hover{background:#24435b}time,b{display:inline-block;min-width:65px}time{color:#b3cbe0}
footer{margin-top:30px;border-top:1px solid #304660;padding-top:16px}footer a{margin-right:16px}
</style>"""
        + f"""<main><header><div><small>GAME EXAM　/　{models}</small><h1>{title}</h1>
<p>正式赛　·　2 圈　·　{end / 60:.2f} 秒赛道时间　·　60 Hz</p></div>
<nav><a href="demo.html">▶ 观看 3D 回放</a> <a href="race.mp4">比赛视频</a></nav></header>
<section><table><thead><tr><th>名次</th><th>跟拍车手</th><th>发车位</th><th>完赛 / 进度</th><th>拾取 / 使用</th><th>受击 / 格挡</th><th>得分</th></tr></thead>
<tbody>{"".join(results)}</tbody></table></section>
<h2>两圈赛程</h2><svg viewBox="0 0 990 278" role="img" aria-label="四辆车随时间变化的有效赛程">{"".join(grid)}</svg>
<p>颜色与车手表一致。50% 为首圈终点。未完赛按最终净进度评分。</p>
<h2>比赛事件</h2><p>点击事件，回放会停在该车事件发生前约 1.25 秒。按空格继续，数字键 1 到 4 切换车手。</p>
<article>{"".join(highlights) or "无相关事件"}</article>
<h2>策略与驾驶记录</h2><section><table><thead><tr><th>车手</th><th>版本</th><th>练习局</th><th>决策</th><th>取图</th><th>漂移 / 小喷</th><th>复位</th><th>接触采样帧</th></tr></thead>
<tbody>{"".join(statrows)}</tbody></table></section>
<p>练习局包括局部测试。决策和取图只统计正式赛。道具和接触统计截至各车冲线或停止受控。持续接触会记录多帧。四个发车位不同，单局排名只代表本场。</p>
<footer><a href="drivers.csv">车手数据</a><a href="events.csv">事件表</a><a href="final.json">裁判记录</a><a href="roster.json">提交摘要</a></footer></main></html>""",
        encoding="utf-8",
    )


if __name__ == "__main__":
    import sys

    render(sys.argv[1])
