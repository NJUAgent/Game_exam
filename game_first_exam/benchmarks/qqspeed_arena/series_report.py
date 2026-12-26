"""Offline four-round standings with per-round evidence links."""

import csv
from html import escape
from arena_core import HERE, digest
from match import save, read


def publish(folder, series):
    folder.mkdir(exist_ok=True, parents=True)
    for record in series["records"]:
        n = record["round"]
        if digest(read(folder / f"round-{n}/final.json")) != record["final"]:
            raise ValueError("official record differs from viewer")
    save(folder / "series.json", series)
    with (folder / "standings.csv").open("w", newline="") as fp:
        w = csv.writer(fp)
        w.writerow(
            [
                "rank",
                "name",
                "finishes",
                "points",
                "mean_finish_s",
                "policy_sha256",
                *[f"round_{n}_score" for n in range(1, 5)],
            ]
        )
        for p in series["standings"]:
            w.writerow(
                [
                    p["rank"],
                    p["name"],
                    p["finishes"],
                    p["points"],
                    p["mean_finish_s"],
                    p["policy"],
                    *[r["score"] for r in p["races"]],
                ]
            )
    rows = []
    for p in series["standings"]:
        cells = []
        for r in p["races"]:
            value = (
                f"{r['finish_time_s']:.3f} s"
                if r["finished"]
                else f"{r['progress']:.2%}"
                if r["end_reason"] in ("timeout", "grace_expired")
                else {"driver_error": "脚本错误", "wall_timeout": "执行超时", "no_submission": "未提交"}[
                    r["end_reason"]
                ]
            )
            cells.append(
                f'<td><a href="round-{r["round"]}/demo.html#tick=181&amp;seat={r["slot"]}">{value}</a>'
                f"<small>位 {r['slot'] + 1} · 第 {r['place']} 名</small></td>"
            )
        rows.append(
            f"<tr><td>{p['rank']}</td><th>{escape(p['name'])}</th>{''.join(cells)}"
            f"<td>{p['finishes']} / 4</td><td>{p['points']:.4f}</td></tr>"
        )
    cards = []
    for n, grid in enumerate(series["grids"], 1):
        prefix = f"round-{n}"
        cards.append(
            f'<section><a href="{prefix}/index.html"><img src="{prefix}/cover.jpg" alt="第 {n} 场">'
            f"<strong>第 {n} 场　↗</strong></a><p>{' · '.join(map(escape, grid))}</p>"
            f'<nav><a href="{prefix}/demo.html">3D 回放</a> <a href="{prefix}/race.mp4">视频</a>'
            f' <a href="{prefix}/events.csv">事件</a></nav></section>'
        )
    title = ("11 城" if series["family"] == "city" else "法老金字塔") + (
        " · 道具赛" if series["mode"] == "item" else " · 竞速赛"
    )
    html = (HERE / "series.html").read_text()
    for k, v in (("title", title), ("rows", "".join(rows)), ("cards", "".join(cards))):
        html = html.replace("<!--" + k + "-->", v)
    (folder / "index.html").write_text(html, encoding="utf-8")
