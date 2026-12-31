"""Render a PTCG observation sequence into a self-contained HTML board with card images.

Layout mirrors zjunet/PTCG-Bench's GameBoard: an info bar, the opponent's area on top
(face-down hand, deck/discard, bench x5, active, prize), a stadium divider, and the
agent's area below (visible hand). Card images come from card_images.json (TCGDEX URLs).
"""
import html
import json
from pathlib import Path

CSS = """
body{font-family:system-ui,sans-serif;background:#0f172a;color:#e2e8f0;margin:0;padding:16px}
.board{max-width:1000px;margin:0 auto}
.controls{position:sticky;top:0;background:#1e293b;border:1px solid #334155;border-radius:8px;padding:10px 14px;display:flex;align-items:center;gap:12px;z-index:10;margin-bottom:12px}
.controls button{background:#334155;color:#e2e8f0;border:none;border-radius:6px;padding:6px 12px;font-size:15px;cursor:pointer;min-width:40px}
.controls button:hover{background:#475569}
.controls #counter{font-size:13px;color:#94a3b8;min-width:80px;text-align:center}
.controls input[type=range]{flex:1;accent-color:#38bdf8}
.controls label{font-size:12px;color:#94a3b8}
.frame{display:none} .frame.active{display:block}
.info{background:#1e293b;border:1px solid #334155;border-radius:8px;padding:6px 14px;display:flex;justify-content:space-between;font-size:13px;color:#94a3b8;margin-bottom:10px}
.info b{color:#38bdf8;font-weight:600}
.side{border:1px solid #334155;border-radius:12px;background:#111c30;overflow:hidden;margin:8px 0}
.side.opp{border-color:#7c4a1d}
.side.you{border-color:#1e4a6b}
.side-header{display:flex;justify-content:space-between;align-items:center;padding:6px 14px;border-bottom:1px solid #26344d;font-size:13px}
.side-header .name{font-weight:700}
.side.opp .name{color:#fbbf24}
.side.you .name{color:#38bdf8}
.side-header .counts{color:#94a3b8;font-size:11px;font-family:ui-monospace,monospace}
.board-row{display:flex;align-items:stretch;gap:12px;padding:10px 14px}
.board-left,.board-right{display:flex;flex-direction:column;gap:8px;justify-content:center;min-width:110px}
.board-center{flex:1;display:flex;flex-direction:column;align-items:center;gap:6px}
.zone-label{font-size:9px;text-transform:uppercase;letter-spacing:2px;color:#64748b;font-weight:700;text-align:center;margin-bottom:3px}
.bench{display:flex;gap:6px}
.card{position:relative;width:92px;height:126px;background:#0b1322;border:1px solid #334155;border-radius:6px;overflow:hidden}
.card img{width:100%;height:100%;object-fit:cover;border-radius:6px;background:#fff}
.card .nm{position:absolute;left:0;right:0;bottom:0;font-size:8px;font-weight:600;background:rgba(15,23,42,.88);padding:1px 3px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.card .sub{position:absolute;left:0;right:0;top:0;font-size:8px;background:rgba(15,23,42,.8);padding:1px 3px}
.card .hp{color:#fca5a5;font-weight:700}
.card .energy{color:#fde68a}
.e{display:inline-block;font-size:7px;color:#0f172a;padding:0 3px;border-radius:2px;margin:0 1px;font-weight:700}
.empty-slot{border:1px dashed #334155;border-radius:6px;width:92px;height:126px;display:flex;align-items:center;justify-content:center;color:#475569;font-size:9px}
.card-back{width:92px;height:126px;border-radius:6px;background:repeating-linear-gradient(45deg,#16264a 0 6px,#1d3260 6px 12px);border:1px solid #2a3f66;position:relative}
.card-back::after{content:'';position:absolute;inset:5px;border:1px dashed #3a5480;border-radius:3px}
.count{position:absolute;bottom:3px;right:3px;background:rgba(15,23,42,.92);color:#e2e8f0;font-size:10px;font-weight:700;padding:0 5px;border-radius:3px;font-family:ui-monospace,monospace}
.nocard{width:92px;height:126px;border:1px dashed #475569;border-radius:6px;display:flex;align-items:center;justify-content:center;font-size:9px;color:#64748b;text-align:center;padding:2px;box-sizing:border-box;overflow:hidden}
.hand-row{border-top:1px solid #26344d;padding:6px 14px 8px}
.hand{display:flex;gap:6px;overflow-x:auto;padding:4px 2px}
.hand .card,.hand .card-back,.hand .nocard{flex-shrink:0}
.stadium{display:flex;align-items:center;gap:10px;margin:8px 0;color:#64748b;font-size:12px}
.stadium .line{flex:1;height:1px;background:#26344d}
.stadium .val{color:#38bdf8;font-weight:600}
.events{background:#1e293b;border:1px solid #334155;border-radius:8px;padding:6px 12px;margin:8px 0;font-size:12px;color:#cbd5e1}
.events div{margin:2px 0}
"""

JS = """
const frames = [...document.querySelectorAll('.frame')];
const slider = document.getElementById('slider');
const counter = document.getElementById('counter');
const playBtn = document.getElementById('play');
let cur = 0, playing = false, timer = null;
function speed() { return parseInt(document.getElementById('speed').value, 10); }
function show(i) {
  cur = Math.max(0, Math.min(frames.length - 1, i));
  frames.forEach((f, j) => f.classList.toggle('active', j === cur));
  slider.value = cur; counter.textContent = (cur + 1) + ' / ' + frames.length;
  playBtn.textContent = playing ? '\\u23F8' : '\\u25B6';
}
function playPause() {
  playing = !playing;
  if (playing) { timer = setInterval(() => { if (cur >= frames.length - 1) { playing = false; clearInterval(timer); show(cur); } else show(cur + 1); }, speed()); }
  else clearInterval(timer);
  show(cur);
}
document.getElementById('prev').onclick = () => { playing = false; clearInterval(timer); show(cur - 1); };
document.getElementById('next').onclick = () => { playing = false; clearInterval(timer); show(cur + 1); };
playBtn.onclick = playPause;
slider.oninput = () => { playing = false; clearInterval(timer); show(parseInt(slider.value, 10)); };
show(0);
"""

ENERGY_COLORS = {
    "fire": "#f97316", "water": "#38bdf8", "grass": "#22c55e", "lightning": "#eab308",
    "psychic": "#a855f7", "fighting": "#b45309", "darkness": "#334155", "metal": "#94a3b8",
    "colorless": "#cbd5e1", "rainbow": "#f472b6",
}


def load_images(cache_path):
    cache = json.loads(Path(cache_path).read_text(encoding="utf-8"))
    name_to_img = {}
    for card in cache.values():
        name, img = card.get("name"), card.get("img")
        if name and img:
            name_to_img[name] = img
    return name_to_img


def energy_badges(energy):
    badges = []
    for e in energy:
        c = ENERGY_COLORS.get(e.lower(), "#64748b")
        badges.append(f'<span class="e" style="background:{c}">{html.escape(e)}</span>')
    return "".join(badges)


def card_html(card, images):
    if not isinstance(card, dict):
        return '<div class="nocard">hidden</div>'
    name = card.get("name", "?")
    img = images.get(name)
    hp = card.get("hp")
    energy = card.get("energy") or []
    tool = ",".join(card.get("tool") or [])
    attach = [a for a in (card.get("attachment") or []) if a != name]
    sub = []
    if hp is not None:
        sub.append(f'<span class="hp">HP {hp}</span>')
    if energy:
        sub.append(energy_badges(energy))
    if tool:
        sub.append(f'<span class="energy">T:{html.escape(tool)}</span>')
    if attach:
        sub.append(f'<span class="energy">+{html.escape(",".join(attach))}</span>')
    if img:
        body = f'<img src="{html.escape(img)}" alt="{html.escape(name)}">'
    else:
        body = f'<div class="nocard">{html.escape(name)}</div>'
    return (f'<div class="card">{body}'
            f'<div class="nm">{html.escape(name)}</div>'
            f'<div class="sub">{" ".join(sub)}</div></div>')


def card_back_html(count=None):
    badge = f'<span class="count">{count}</span>' if count is not None else ""
    return f'<div class="card-back">{badge}</div>'


def discard_html(discard, images):
    if not discard:
        return '<div class="empty-slot">discard</div>'
    top = discard[-1]
    if not isinstance(top, dict):
        return '<div class="empty-slot">discard</div>'
    img = images.get(top.get("name"))
    if img:
        body = f'<img src="{html.escape(img)}" alt="{html.escape(top.get("name", "?"))}">'
    else:
        body = f'<div class="nocard">{html.escape(top.get("name", "?"))}</div>'
    return f'<div class="card">{body}<span class="count">{len(discard)}</span></div>'


def bench_html(bench, images):
    slots = []
    for i in range(5):
        card = bench[i] if i < len(bench) else None
        slots.append(card_html(card, images) if isinstance(card, dict) else '<div class="empty-slot"></div>')
    return '<div class="bench">' + "".join(slots) + "</div>"


def side_html(label, side, images, is_opponent):
    cls = "opp" if is_opponent else "you"
    header = (
        f'<div class="side-header"><span class="name">{html.escape(label)}</span>'
        f'<span class="counts">Hand {side.get("hand_count", 0)} · Deck {side.get("deck_count", 0)} · '
        f'Disc {len(side.get("discard") or [])} · Prize {side.get("prize_count", 0)}</span></div>'
    )
    active = (side.get("active") or [None])[0]
    active_html = card_html(active, images) if isinstance(active, dict) else '<div class="empty-slot">active</div>'
    prize = card_back_html(side.get("prize_count", 0))
    deck = card_back_html(side.get("deck_count", 0))
    disc = discard_html(side.get("discard") or [], images)

    board_left = (
        f'<div class="board-left"><div><div class="zone-label">Deck</div>{deck}</div>'
        f'<div><div class="zone-label">Discard</div>{disc}</div></div>'
    )
    board_right = f'<div class="board-right"><div><div class="zone-label">Prize</div>{prize}</div></div>'
    board_center = (
        f'<div class="board-center">'
        f'<div><div class="zone-label">Bench</div>{bench_html(side.get("bench") or [], images)}</div>'
        f'<div><div class="zone-label">Active</div>{active_html}</div></div>'
    )
    row = f'<div class="board-row">{board_left}{board_center}{board_right}</div>'

    hand = side.get("hand")
    if is_opponent:
        backs = "".join(card_back_html() for _ in range(side.get("hand_count", 0)))
        hand_html = f'<div class="hand-row"><div class="zone-label">Hand ({side.get("hand_count", 0)})</div><div class="hand">{backs}</div></div>'
    else:
        cards = "".join(card_html(c, images) for c in (hand or []) if isinstance(c, dict))
        hand_html = f'<div class="hand-row"><div class="zone-label">Hand ({len(hand or [])})</div><div class="hand">{cards or "<span style='color:#64748b;font-size:11px'>empty</span>"}</div></div>'

    parts = [header]
    if is_opponent:
        parts.append(hand_html)  # opponent hand above the board
    parts.append(row)
    if not is_opponent:
        parts.append(hand_html)  # agent hand below the board
    return f'<div class="side {cls}">' + "".join(parts) + "</div>"


def obs_html(obs, images):
    parts = [
        f'<div class="info"><span>Turn <b>{obs.get("turn_number")}</b> · Decision <b>{obs.get("timestep")}</b></span></div>'
    ]
    events = obs.get("auto_events") or []
    if events:
        parts.append('<div class="events">' + "\n".join(
            f"<div>{html.escape(str(e))}</div>" for e in events[-4:]) + "</div>")
    parts.append(side_html("OPPONENT", obs.get("opponent", {}), images, is_opponent=True))
    stadium = obs.get("stadium") or []
    stadium_txt = ", ".join(c.get("name", "?") for c in stadium if isinstance(c, dict)) or "none"
    parts.append(f'<div class="stadium"><div class="line"></div><span>STADIUM</span><span class="val">{html.escape(stadium_txt)}</span><div class="line"></div></div>')
    parts.append(side_html("YOU", obs.get("self", {}), images, is_opponent=False))
    return "\n".join(parts)


def render(observations, cache_path):
    images = load_images(cache_path)
    frames = []
    for i, obs in enumerate(observations):
        frames.append(f"<div class='frame' id='frame-{i}'>{obs_html(obs, images)}</div>")
    controls = (
        "<div class='controls'>"
        "<button id='prev'>&#9664;</button>"
        "<button id='play'>&#9654;</button>"
        "<button id='next'>&#9654;</button>"
        "<span id='counter'></span>"
        "<input type='range' id='slider' min='0' max='{max_i}' value='0'>"
        "<label>speed <select id='speed'>"
        "<option value='1200'>slow</option><option value='700' selected>normal</option>"
        "<option value='350'>fast</option></select></label>"
        "</div>"
    ).format(max_i=len(frames) - 1)
    return ("<!doctype html><meta charset='utf-8'><title>PTCG 观战</title>"
            f"<style>{CSS}</style><div class='board'>{controls}"
            + "\n".join(frames) + f"</div><script>{JS}</script>")
