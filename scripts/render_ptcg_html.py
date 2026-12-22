#!/usr/bin/env python3
"""Render a PTCG observation (or a JSONL of observations) into a self-contained HTML
board with card images, mirroring zjunet/PTCG-Bench's GameBoard.

Usage:
    python scripts/render_ptcg_html.py <observations.jsonl|observation.json> [out.html]
"""
import html
import json
import sys
from pathlib import Path

CACHE = Path(__file__).resolve().parents[1] / "game_first_exam/benchmarks/ptcg/card_images.json"

CSS = """
body{font-family:system-ui,sans-serif;background:#1e293b;color:#e2e8f0;margin:0;padding:16px}
.board{max-width:1000px;margin:0 auto}
h1{font-size:20px;margin:4px 0} .meta{color:#94a3b8;font-size:13px;margin-bottom:12px}
.side{margin:14px 0} .side h2{font-size:14px;border-left:4px solid #38bdf8;padding-left:8px;margin:0 0 6px}
.zone{display:flex;flex-wrap:wrap;gap:8px;margin:6px 0}
.card{width:120px;background:#0f172a;border:1px solid #334155;border-radius:8px;padding:4px;text-align:center}
.card img{width:110px;height:150px;object-fit:contain;border-radius:4px;background:#fff}
.card .nm{font-size:11px;font-weight:600;margin-top:2px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.card .sub{font-size:10px;color:#94a3b8}
.nocard{width:120px;height:150px;border:1px dashed #475569;border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:11px;color:#64748b;text-align:center;padding:4px;box-sizing:border-box}
.hp{font-size:11px;color:#fca5a5} .energy{font-size:10px;color:#fde68a}
.events{background:#0f172a;border:1px solid #334155;border-radius:8px;padding:8px 12px;margin:10px 0;font-size:13px}
.events div{margin:2px 0} .summary{color:#94a3b8;font-size:12px;margin:2px 0}
"""


def load_images():
    cache = json.loads(Path(CACHE).read_text(encoding="utf-8"))
    name_to_img = {}
    for card in cache.values():
        name, img = card.get("name"), card.get("img")
        if name and img:
            name_to_img[name] = img
    return name_to_img


def card_html(card, images):
    if not isinstance(card, dict):
        return '<div class="nocard">hidden</div>'
    name = card.get("name", "?")
    img = images.get(name)
    hp = card.get("hp")
    energy = ",".join(card.get("energy") or [])
    tool = ",".join(card.get("tool") or [])
    if img:
        body = f'<img src="{html.escape(img)}" alt="{html.escape(name)}">'
    else:
        body = f'<div class="nocard">{html.escape(name)}</div>'
    sub = []
    if hp is not None:
        sub.append(f'<span class="hp">HP {hp}</span>')
    if energy:
        sub.append(f'<span class="energy">{html.escape(energy)}</span>')
    if tool:
        sub.append(f'<span class="energy">T:{html.escape(tool)}</span>')
    return (f'<div class="card">{body}<div class="nm">{html.escape(name)}</div>'
            f'<div class="sub">{" ".join(sub)}</div></div>')


def side_html(label, side, images):
    out = [f'<div class="side"><h2>{label} · {html.escape(str(side.get("id", "?"))).upper()}</h2>']
    out.append(f'<div class="summary">Prize {side.get("prize_count", 0)} · Hand {side.get("hand_count", 0)} · '
               f'Deck {side.get("deck_count", 0)} · Discard {len(side.get("discard") or [])}</div>')
    out.append('<div class="zone">')
    for card in (side.get("active") or []) + (side.get("bench") or []):
        out.append(card_html(card, images))
    out.append("</div></div>")
    return "\n".join(out)


def obs_html(obs, images, idx):
    parts = [f'<h1>PTCG 对局 · Turn {obs.get("turn_number")} · Decision {obs.get("timestep")}</h1>',
             f'<div class="meta">opponent_policy={obs.get("viewer", {}).get("opponent_policy", "?") if isinstance(obs.get("viewer"), dict) else "?"}</div>']
    events = obs.get("auto_events") or []
    if events:
        parts.append('<div class="events">' + "\n".join(f"<div>{html.escape(str(e))}</div>" for e in events[-6:]) + "</div>")
    parts.append(side_html("OPPONENT", obs.get("opponent", {}), images))
    if obs.get("stadium"):
        parts.append('<div class="summary">STADIUM: ' +
                     html.escape(", ".join(c.get("name", "?") for c in obs["stadium"])) + "</div>")
    parts.append(side_html("YOU", obs.get("self", {}), images))
    hand = (obs.get("self", {}) or {}).get("hand") or []
    parts.append('<div class="side"><h2>YOUR HAND</h2><div class="zone">')
    parts += [card_html(c, images) for c in hand]
    parts.append("</div></div>")
    return "\n".join(parts)


def render_one(data, images, idx):
    obs = data.get("observation", data)
    return obs_html(obs, images, idx)


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    src = Path(argv[0])
    out = Path(argv[1]) if len(argv) > 1 else src.with_suffix(".html")
    images = load_images()
    text = src.read_text(encoding="utf-8")
    body = []
    try:
        lines = [json.loads(l) for l in text.splitlines() if l.strip()]
    except json.JSONDecodeError:
        lines = [json.loads(text)]
    for i, line in enumerate(lines):
        body.append(render_one(line, images, i))
    html_doc = (f"<!doctype html><meta charset='utf-8'><title>PTCG 观战</title>"
                f"<style>{CSS}</style><div class='board'>" + "\n<hr>\n".join(body) + "</div>")
    out.write_text(html_doc, encoding="utf-8")
    print(f"wrote {out} ({len(lines)} frames)")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
