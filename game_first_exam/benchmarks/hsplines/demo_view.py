"""Presentation of verified Hallucinating Splines snapshots. No game actions or model calls."""

import functools
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageFont, ImageDraw

root = Path(os.environ.get("HSPLINES_HOME", "/opt/hsplines")) / "fonts/usr/share/fonts/truetype"
fonts = {"zh": str(root / "wqy/wqy-zenhei.ttc")}
for name, kind in [("b", "Sans-Bold"), ("m", "SansMono"), ("mb", "SansMono-Bold")]:
    fonts[name] = str(root / "dejavu" / ("DejaVu" + kind + ".ttf"))
bg = "#0b1726"
panel = "#15273b"
paper = "#f1f6fc"
sub = "#b4c7da"
mute = "#8499b2"
teal = "#5ee7cd"
red = "#ff9286"
gold = "#ffce76"
blue = "#7cbfff"
tools = dict(
    nuclear="核电站",
    road="道路",
    wire="电线",
    commercial="商业区",
    industrial="工业区",
    residential="住宅区",
    rail="铁路",
    coal="燃煤电厂",
    fire="消防站",
    police="警察局",
    airport="机场",
    stadium="体育场",
    park="公园",
    port="港口",
    bulldozer="推土机",
)
sizes = dict(
    nuclear=4, coal=4, port=4, stadium=4, airport=6, commercial=3, industrial=3, residential=3, fire=3, police=3
)
centers = {816: "核电", 750: "煤电", 765: "消防", 774: "警局", 716: "机场", 698: "港口", 784: "球场", 800: "球场"}


def points(command):
    args = command.split()
    if args[0] == "batch":
        return [tuple(map(int, item.split()[1:3])) for item in command[6:].split(";")]
    if args[0] in ("place", "line", "rect"):
        x, y = map(int, args[2:4])
        if args[0] == "place":
            return [(x, y)]
        u, v = map(int, args[4:])
        return [(x, y), (u, v) if args[0] == "line" else (min(x + u - 1, 119), min(y + v - 1, 99))]
    return []


def viewport(states):
    coords = [point for state in states for point in points(state["cmd"])]
    if not coords:
        return 0, 0, 7
    xs, ys = zip(*coords)
    if max(xs) - min(xs) > 55 or max(ys) - min(ys) > 32:
        return 0, 0, 7
    return max(0, min(60, (min(xs) + max(xs) - 59) // 2)), max(0, min(63, (min(ys) + max(ys) - 36) // 2)), 20


@functools.lru_cache(None)
def font(style, n):
    return ImageFont.truetype(fonts[style], n)


def cmap(z):
    if z == 0:
        return "#c4cda8"
    if z < 21:
        return "#3987b6"
    if z < 44:
        return ["#39785c", "#478869", "#3d7e60"][z % 3]
    if z < 64:
        return "#a29985"
    if z < 208:
        return "#3a4656"
    if z < 224:
        return "#ffdc5b"
    if z < 240:
        return "#868fa0"
    if z < 405:
        return "#60de9a"
    if z < 423:
        return "#f89ca0"
    if z < 612:
        return "#569fff"
    if z < 693:
        return "#ffa459"
    return "#bc8afb"


def kind(z):
    return 240 <= z <= 404 or 423 <= z <= 692


rgb = [tuple(bytes.fromhex(cmap(i)[1:])) for i in range(1024)]


class View:
    def __init__(self, states, instance, final):
        self.seq = states
        self.limit = instance["horizon_months"]
        self.starter = instance["family"] == "starter"
        self.x0, self.y0, self.unit = viewport(states)
        self.end = (
            "本局结束 · 完成期限"
            if final["metrics"]["horizon_completed"]
            else "本局结束 · 破产"
            if final["metrics"]["bankrupt"]
            else "本局结束 · 未完成期限"
        )

    def loc(self, x, y):
        if self.unit == 7:
            return (242 + x * 7, 273 + y * 7)
        return (62 + (x - self.x0) * 20, 253 + (y - self.y0) * 20)

    def txt(self, x, y, s, n=25, c=paper, style="zh", anchor="l", bold=0, limit=0):
        s = str(s)
        while limit and font(style, n).getlength(s) > limit:
            n -= 1
        f = font(style, n)
        box = f.getbbox(s)
        w = box[2] - box[0]
        left = int(x - (w if anchor == "r" else w / 2 if anchor == "c" else 0))
        self.dr.text(
            (left - box[0], int(y - (box[1] + box[3]) / 2)), s, font=f, fill=c, stroke_width=bold, stroke_fill=c
        )

    def rect(self, x, y, w, h, c, r=0, outline=None, width=1):
        self.dr.rounded_rectangle((x, y, x + w - 1, y + h - 1), r, fill=c, outline=outline, width=width)

    def mapdraw(self, a):
        mx, my = 62, 253
        x0, y0 = self.x0, self.y0
        z = a["grid"]
        p = z[y0 : y0 + 37, x0 : x0 + 60]
        mini = Image.new("RGB", (120, 100))
        mini.putdata([rgb[t] for t in z.flat])
        if self.unit == 7:
            self.im.paste(mini.resize((840, 700), Image.Resampling.NEAREST), (242, 273))
            for x in range(0, 120, 10):
                self.txt(245 + x * 7, 251, x, 19, sub, "m", "c")
            for y in range(0, 100, 10):
                self.txt(228, 276 + y * 7, y, 19, sub, "m", "r")
        else:
            self.zoom(p, mini, mx, my, x0, y0)
        self.legend(mx)
        return mini

    def zoom(self, p, mini, mx, my, x0, y0):
        self.im.paste(
            mini.crop((x0, y0, x0 + 60, y0 + 37)).resize((1200, 740), Image.Resampling.NEAREST), (mx, my)
        )
        for i in range(61):
            x, y = self.loc(x0 + i, y0)
            if (x0 + i) % 5 == 0 and i < 60:
                self.txt(x + 10, my - 20, x0 + i, 17, sub, "m", "c")
        for j in range(37):
            x, y = self.loc(x0, y0 + j)
            if (y0 + j) % 5 == 0:
                self.txt(mx - 11, y + 10, y0 + j, 17, sub, "m", "r")
        for j, i in zip(*np.where(p >= 64)):
            x, y = self.loc(i + x0, j + y0)
            t = int(p[j, i])
            if 64 <= t < 208:
                self.rect(x, y, 20, 20, "#394452")
                if t in [66, 77]:
                    self.rect(x + 4, y + 9, 12, 2, "#b5bec7")
                elif t in [67, 78]:
                    self.rect(x + 9, y + 4, 2, 12, "#b5bec7")
                else:
                    self.rect(x + 8, y + 8, 4, 4, "#abb7c4")
                if t == 77:
                    self.rect(x + 6, y, 8, 20, gold)
                if t == 78:
                    self.rect(x, y + 6, 20, 8, gold)
            elif 208 <= t <= 222:
                self.rect(x, y, 20, 20, "#8e792e")
                self.rect(x + 3, y + 3, 14, 14, "#ffdf65", 2)
            elif kind(t):
                hollow = 240 <= t <= 248 or 423 <= t <= 431 or 612 <= t <= 620
                if hollow:
                    self.rect(x + 2, y + 2, 16, 16, "#569a79" if t < 405 else "#4271ac" if t < 612 else "#ad7546")
                else:
                    self.rect(x + 1, y + 1, 18, 18, cmap(t), 2, "#25425a", 1)
                    self.rect(x + 4, y + 4, 10, 3, "#f4f8eb")
            elif t in centers and x >= mx + 20 and y >= my + 20 and x <= mx + 1140 and y <= my + 680:
                self.txt(x + 10, y + 10, centers[t], 22, "#191d3b", "zh", "c", 1)
        grid = Image.new("RGBA", (1200, 740))
        d = ImageDraw.Draw(grid)
        for i in range(0, 1200, 20):
            d.line((i, 0, i, 739), (0, 25, 40, 25))
        for j in range(0, 740, 20):
            d.line((0, j, 1199, j), (0, 25, 40, 25))
        self.im.paste(grid, (mx, my), grid)
        self.rect(mx - 1, my - 1, 1202, 742, None, 0, "#85a6a7", 2)

    def legend(self, mx):
        for k, (c, name) in enumerate(
            [
                ("#394452", "道路"),
                ("#ffdf65", "电线"),
                ("#bc8afb", "设施"),
                ("#60de9a", "住宅"),
                ("#569fff", "商业"),
                ("#ffa459", "工业"),
            ]
        ):
            x = mx + k * 123
            self.rect(x, 1027, 22, 22, c, 4)
            self.txt(x + 32, 1038, name, 22, sub)
        self.txt(1260, 1038, "全城视图" if self.unit == 7 else "带白点的彩色地块已发展", 22, sub, "zh", "r")

    def mark(self, x, y, k=1, fail=False):
        if x < 1 or y < 1 or x + k > 121 or y + k > 101:
            k = 1
        x, y = self.loc(x - int(k > 1), y - int(k > 1))
        scale = self.unit
        side = k * scale
        if x < 62 or x + side > 1262 or y < 253 or y + side > 993:
            return
        self.rect(x, y, side, side, None, 2, "#101c2e", 3)
        self.rect(x + 1, y + 1, side - 2, side - 2, None, 1, "#ff5146" if fail else "white", 2 if side > 7 else 1)
        if fail:
            for c, w in [("#351925", 7), ("#ff584f", 4)]:
                self.dr.line((x - 2, y - 2, x + side + 2, y + side + 2), c, w)
                self.dr.line((x + side + 2, y - 2, x - 2, y + side + 2), c, w)

    def sidebar(self, a, i, mini):
        cmd = a["cmd"]
        fb = a["fb"]
        args = cmd.split()
        verb = args[0]
        tool = args[1] if len(args) > 1 else ""
        self.rect(1290, 218, 582, 836, panel, 20)
        self.txt(1320, 256, "本步指令" if i else "初始状态", 23, teal, "zh", "l", 1)
        self.txt(1840, 256, ("STEP  %02d / %02d" % (i, len(self.seq) - 1)), 21, sub, "mb", "r")
        batch = verb == "batch"
        if batch:
            parts = [s.split() for s in cmd[6:].split(";")]
            tool = parts[0][0]
            flag = " ".join(parts[0][3:])
            mixed = any(p[0] != tool or p[3:] != parts[0][3:] for p in parts)
            title = "混合批量施工" if mixed else "批量施工 · " + tools[tool]
            raw = f"batch ...  × {len(parts)}" if mixed else f"batch {tool} X Y {flag}  × {len(parts)}"
        else:
            raw = cmd if i else "game.observe()"
            if verb == "advance":
                title = f"推进 {fb['months_advanced']} 个月"
            elif verb == "place":
                title = "单项施工 · " + tools[tool]
            elif verb in ("rect", "line"):
                title = ("矩形边框 · " if verb == "rect" else "沿线铺设 · ") + tools[tool]
            elif verb == "tax":
                title = "调整税率"
            elif verb == "budget":
                title = "调整维护预算"
            elif verb == "observe":
                title = "城市初始状态"
            else:
                raise ValueError("unsupported demo command")
        self.txt(1320, 312, title, 36, paper, "zh", "l", 1)
        self.rect(1316, 350, 530, 64, "#0a192b", 10)
        self.txt(1333, 382, raw, 26, teal, "mb", limit=494)
        if batch:
            done = fb["succeeded"]
            fail = fb["failed"]
            skip = fb["skipped"]
            for j, (num, name, c) in enumerate([(done, "成功", teal), (fail, "失败", red), (skip, "跳过", mute)]):
                self.txt(1320 + j * 178, 454, f"{name}  {num}", 25, c, "zh", "l", 1)
            self.txt(1320, 506, "按行显示工具、坐标及标志" if mixed else "坐标 (X,Y)  按行执行", 22, sub)
            if not mixed and flag:
                self.txt(1842, 506, "b 清障  r 修路  p 供电", 20, sub, "zh", "r")
            for j, p in enumerate(parts):
                x, y = map(int, p[1:3])
                ok = j < done
                bad = bool(fail) and j == done
                if ok or bad:
                    self.mark(x, y, sizes.get(p[0], 1), bad)
                left = 1316 + (j % 5) * 107
                top = 536 + (j // 5) * 40
                self.rect(left, top, 100, 36, "#164047" if ok else "#64303a" if bad else "#213246", 5)
                color = teal if ok else "#ffb8ad" if bad else "#9baabd"
                if mixed:
                    self.txt(
                        left + 50, top + 9, tools[p[0]] + " " + "".join(p[3:]), 15, color, "zh", "c", limit=98
                    )
                self.txt(left + 50, top + (27 if mixed else 18), f"{x},{y}", 15 if mixed else 21, color, "mb", "c")
            if fail:
                why = {"insufficient_funds": "资金不足", "needs_bulldoze": "需要清障"}.get(
                    fb["results"][-1].get("reason"), "放置失败"
                )
                msg = f"第 {done + 1} 项{why}，批次停止"
            else:
                msg = "本批次全部完成"
            self.txt(1320, 963, msg, 24, red if fail else paper)
            self.txt(1320, 1012, "本步支出", 22, sub)
            self.txt(1840, 1012, f"{fb['total_cost']:,}", 28, gold, "b", "r")
            return
        if verb == "advance":
            msg = f"模拟进度   {a['month']} / {self.limit} 个月"
            desc = f"当前税率  {a['tax']}%"
        elif verb == "place":
            x, y = map(int, args[2:4])
            self.mark(x, y, sizes.get(tool, 1), not fb["success"])
            msg = f"位置  ({x}, {y})   " + "  ".join(
                {"b": "自动清障", "r": "自动修路", "p": "自动供电"}[f] for f in "".join(args[4:])
            )
            desc = ("施工完成" if fb["success"] else "施工失败") + f"，支出 {fb['cost']:,}"
        elif verb in ("line", "rect"):
            x, y, u, v = map(int, args[2:])
            msg = f"从 ({x}, {y}) 到 ({u}, {v})" if verb == "line" else f"左上角 ({x}, {y})     尺寸 {u} × {v}"
            if fb.get("reason") == "outside_map":
                desc = "施工失败，矩形超出地图"
            else:
                desc = f"铺设 {fb['tiles_placed']} / {fb['tiles_attempted']} 格，支出 {fb['cost']:,}"
                for yy, xx in zip(*np.where(a["grid"] != self.seq[i - 1]["grid"])):
                    self.mark(int(xx), int(yy))
        elif verb == "tax":
            msg = f"税率从 {self.seq[i - 1]['tax']}% 调至 {a['tax']}%"
            desc = "本步不推进模拟时间"
        elif verb == "budget":
            msg = f"消防 {args[1]}%    警务 {args[2]}%    道路 {args[3]}%"
            desc = "本步不推进模拟时间"
        else:
            msg = f"模拟期限  {self.limit} 个月"
            desc = "只有 advance 会推进游戏时间"
        self.txt(1320, 461, msg, 27, paper, limit=515)
        self.txt(1320, 509, desc, 23, sub)
        self.rect(1320, 552, 520, 2, "#344963")
        self.txt(1320, 596, "全城地图", 24, sub)
        self.im.paste(mini.resize((420, 350), Image.Resampling.NEAREST), (1370, 632))
        if self.unit == 20:
            self.txt(1840, 596, "白框为左侧放大区域", 21, sub, "zh", "r")
            self.rect(1370 + round(self.x0 * 3.5), 632 + round(self.y0 * 3.5), 210, 130, None, 0, "#122336", 6)
            self.rect(1372 + round(self.x0 * 3.5), 634 + round(self.y0 * 3.5), 206, 126, None, 0, "white", 3)
        self.txt(1580, 1016, "120 × 100 格", 23, teal, "zh", "c")

    def render(self, i):
        a = self.seq[i]
        self.im = Image.new("RGB", (1920, 1080), bg)
        self.dr = ImageDraw.Draw(self.im)
        self.txt(53, 49, "起步城市" if self.starter else "滨水城市", 35, paper, "zh", "l", 1)
        self.txt(230, 50, "STARTER" if self.starter else "WATERFRONT", 24, teal, "b")
        self.txt(485, 50, "Hallucinating Splines", 23, sub, "m")
        self.txt(
            1870,
            50,
            self.end
            if i == len(self.seq) - 1
            else "执行后状态  ·  主图白框标出施工，红叉表示失败"
            if i
            else "城市建设视图  ·  右侧查看全城位置",
            23,
            sub,
            "zh",
            "r",
        )
        for j, (key, title, c) in enumerate(
            [
                ("month", "游戏时间", paper),
                ("population", "人口", teal),
                ("funds", "资金", gold),
                ("score", "城市评分", blue),
            ]
        ):
            x = 48 + j * 459
            self.rect(x, 88, 447, 111, panel, 15)
            self.txt(x + 22, 117, title, 22, sub)
            val = a[key]
            if not j:
                self.txt(x + 22, 163, f"{a['year']} 年 {a['m']} 月", 33, c, "zh", "l", 1)
                self.txt(x + 419, 164, f"{val} / {self.limit} 月", 22, sub, "zh", "r")
                if val:
                    self.rect(x + 16, 195, max(2, int(415 * val / self.limit)), 4, teal, 2)
            else:
                self.txt(x + 22, 163, f"{val:,}", 40, c, "b")
                diff = val - self.seq[max(i - 1, 0)][key]
                self.txt(
                    x + 420,
                    162,
                    f"{diff:+,}" if diff else "—",
                    26,
                    teal if diff > 0 else red if diff < 0 else mute,
                    "b",
                    "r",
                )
        mini = self.mapdraw(a)
        self.sidebar(a, i, mini)
        return self.im
