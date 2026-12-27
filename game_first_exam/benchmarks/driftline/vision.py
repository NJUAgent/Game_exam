"""Course outline and derived MP4 graphics. The software view is spectator-only."""

import base64
import io

from PIL import Image, ImageDraw
from progress import xyz

W, H = 240, 136


def png(image):
    stream = io.BytesIO()
    image.save(stream, format="PNG", compress_level=2)
    return base64.b64encode(stream.getvalue()).decode()


def axes(q):
    x, y, z, w = (q[k] for k in "xyzw")
    return (
        (1 - 2 * (y * y + z * z), 2 * (x * y + w * z), 2 * (x * z - w * y)),
        (2 * (x * y - w * z), 1 - 2 * (x * x + z * z), 2 * (y * z + w * x)),
        (2 * (x * z + w * y), 2 * (y * z - w * x), 1 - 2 * (x * x + y * y)),
    )


def outline(road, size=(720, 540), margin=30):
    points = road["points"]
    xs, _, zs = zip(*(p["c"] for p in points))
    w, h = size
    scale = min(
        (w - 2 * margin) / (max(xs) - min(xs)), (h - 2 * margin) / (max(zs) - min(zs))
    )

    def project(c):
        return (
            round(w / 2 - (c[0] - (max(xs) + min(xs)) / 2) * scale),
            round(h / 2 - (c[2] - (max(zs) + min(zs)) / 2) * scale),
        )

    image = Image.new("RGB", size, "#0c1726")
    draw = ImageDraw.Draw(image)
    pts = [project(p["c"]) for p in points]
    for color, width in [("#283d53", 14), ("#dbe9f7", 7)]:
        draw.line(pts + [pts[0]], fill=color, width=width, joint="curve")
    x, y = pts[0]
    draw.polygon([(x, y - 10), (x - 8, y + 8), (x + 8, y + 8)], fill="#16c99a")
    return image


def prepare(road):
    pts = road["points"]
    gates = {
        min(range(len(pts)), key=lambda i: abs(pts[i]["s"] - s))
        for s in [road["line"] - road["total"]] + [g["s"] for g in road["gates"]]
    }
    tiles = [
        (p["c"], p, pts[(i + 1) % len(pts)], i in gates, i)
        for i, p in enumerate(pts)
        if not p["gap"]
    ]

    return tiles, road.get("barriers", [])


def view(scene, state):
    tiles, barriers = scene
    x, y, z = xyz(state["position"])
    left, up, forward = axes(state["orientation"])

    def camera(c):
        dx, dy, dz = c[0] - x, c[1] - y, c[2] - z
        return (
            dx * left[0] + dy * left[1] + dz * left[2],
            dx * up[0] + dy * up[1] + dz * up[2] - 3.2,
            dx * forward[0] + dy * forward[1] + dz * forward[2] + 6.2,
        )

    def project(c):
        a, b, d = camera(c)
        return (120 - 129 * a / max(0.4, d), 41 - 129 * b / max(0.4, d))

    image = Image.new("RGB", (W, H), "#91cce3")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 42, W, H), fill="#648c76")
    visible = []
    for c, p, q, gate, i in tiles:
        if abs(c[0] - x) > 92 or abs(c[2] - z) > 92:
            continue
        a, b, d = camera(c)
        if 1.7 < d < 95 and abs(a) < d + 18 and abs(b) < 0.78 * d + 18:
            visible.append((d, i, p, q, gate))
    for d, i, p, q, gate in sorted(visible, reverse=True):
        a, b, c, e = project(p["l"]), project(p["r"]), project(q["r"]), project(q["l"])
        paint = {
            "turbo": "#f6b530",
            "turbo-red": "#eb5e37",
            "dirt": "#ae7758",
            "ice": "#a5dcea",
            "grass": "#74aa61",
        }
        draw.polygon(
            [a, b, c, e],
            fill=paint.get(p.get("zone"), "#343e4e" if i % 8 < 4 else "#364050"),
        )
        width = max(1, int(38 / d))
        for start, end in [(a, e), (b, c)]:
            draw.line(
                [start, end], fill="#ff6c4f" if i % 4 < 2 else "#f1f6ff", width=width
            )
        if p["wall"] and q["wall"]:
            p1, q1 = list(map(project, p["wall"])), list(map(project, q["wall"]))
            draw.polygon(p1 + q1[::-1], fill="#525d71")
            draw.line([p1[-1], q1[-1]], fill="#f4bf4b", width=width)
        if gate:
            draw.line([a, b], fill="#42e8cf", width=width + 1)
    for a, b, h in barriers:
        da, db = camera(a)[2], camera(b)[2]
        if min(da, db) > 2 and max(da, db) < 64:
            draw.polygon(
                [
                    project(a),
                    project(b),
                    project([b[0], b[1] + h, b[2]]),
                    project([a[0], a[1] + h, a[2]]),
                ],
                fill="#cc463d",
            )
    draw.rounded_rectangle((98, 96, 142, 121), 5, fill="#071726")
    draw.polygon(
        [(104, 114), (107, 92), (113, 87), (128, 87), (135, 92), (137, 114)],
        fill="#ffa937",
    )
    draw.rectangle((109, 93, 132, 101), fill="#223142")
    draw.rectangle((103, 109, 137, 114), fill="#ff5647")
    return image
