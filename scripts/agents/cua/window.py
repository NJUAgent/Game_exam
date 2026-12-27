"""Native desktop window for one live canvas. Only its own focused controls send input."""
import base64
from collections import deque
import io
import json
import math
import os
import queue
import sys
import threading
import time


def fit(canvas, viewport):
    """Integer destination rectangle in Tk window units, including letterboxing."""
    w, h = canvas
    width, height = viewport
    ratio = min(width / w, height / h)
    rw, rh = max(1, round(w * ratio)), max(1, round(h * ratio))
    return (width - rw) // 2, (height - rh) // 2, rw, rh


def project(x, y, rect, canvas):
    """Map the center of a displayed pixel to a native pixel. Ignore all margins."""
    left, top, w, h = rect
    x, y = x - left, y - top
    if 0 <= x < w and 0 <= y < h:
        return int((x + 0.5) * canvas[0] / w), int((y + 0.5) * canvas[1] / h)
    return None


def keyboard(symbol, char, modifiers):
    # Never forward system shortcuts, modifiers, clipboard contents or global keys.
    if modifiers & (0x4 | 0x8 | 0x10_000 | 0x20_000) or (sys.platform == "darwin" and modifiers & 0x10):
        return None
    if symbol in {"Return", "BackSpace", "Left", "Right", "Up", "Down", "space"}:
        return dict(type="key", key=symbol)
    if len(char) == 1 and char.isascii() and char.isprintable():
        return dict(type="type", text=char)
    return None


class Window:
    def __init__(self, root, instruction, send):
        import tkinter as tk

        self.root, self.send = root, send
        self.frame = self.photo = self.image = self.rect = self.hover = self.confirm = None
        self.pending = deque()
        self.busy = True
        self.closing = False
        self.started = self.last = 0
        self.inbox = queue.SimpleQueue()
        title, _, body = instruction.strip().partition("\n")
        title = title.lstrip("# ").strip()
        root.title("Game Exam  ·  " + title)
        root.minsize(740, 510)
        w, h = min(1056, root.winfo_screenwidth()-44), min(736, root.winfo_screenheight()-112)
        root.geometry(f"{w}x{h}+{(root.winfo_screenwidth()-w)//2}+{max(45,(root.winfo_screenheight()-h)//2)}")
        root.protocol("WM_DELETE_WINDOW", self.finish)
        bg, paper, ink, muted, accent = "#10171e", "#19242d", "#f1f6f8", "#a0b3c2", "#76e5c3"
        face = "Avenir Next" if sys.platform == "darwin" else "DejaVu Sans"
        mono = "Menlo" if sys.platform == "darwin" else "DejaVu Sans Mono"
        root.configure(bg=bg)

        def label(parent, text, color=ink, font=(face, -16, "bold")):
            return tk.Label(parent, text=text, font=font, fg=color, bg=parent["bg"], bd=0, padx=0, pady=0)

        bar = tk.Frame(root, bg=bg, height=72)
        bar.pack(fill="x", padx=22)
        bar.pack_propagate(False)
        label(bar, "GAME  EXAM", accent, (mono, -14, "bold")).pack(side="left")
        label(bar, " / ", "#547080", (face, -23)).pack(side="left", padx=8)
        label(bar, title, font=(face, -21, "bold")).pack(side="left")
        self.timer = label(bar, "--:--", ink, (mono, -22, "bold"))
        self.timer.pack(side="right")
        label(bar, "TIME LEFT", muted, (mono, -11)).pack(side="right", padx=12)
        bottom = tk.Frame(root, bg=bg, height=64)
        bottom.pack(side="bottom", fill="x", padx=22)
        bottom.pack_propagate(False)
        self.status = label(bottom, "Connecting to game…", accent, (face, -14, "bold"))
        self.status.pack(side="left")
        self.stats = label(bottom, "", muted, (mono, -12))
        self.stats.pack(side="right")

        panel = tk.Frame(root, width=292, bg=paper)
        panel.pack(side="right", fill="y", padx=(20, 22))
        panel.pack_propagate(False)
        self.button = label(panel, "Finish", bg, (face, -16, "bold"))
        self.button.configure(bg=accent, cursor="hand2", pady=12)
        self.button.pack(side="bottom", fill="x", padx=18, pady=18)
        self.button.bind("<ButtonRelease-1>", lambda e: self.finish())
        label(panel, "TASK", accent, (mono, -13, "bold")).pack(anchor="w", padx=18, pady=(18, 8))
        note = tk.Text(panel, wrap="word", font=(face, -15), fg=ink, bg=paper, padx=0, bd=0,
                       spacing3=4, highlightthickness=0, takefocus=False, cursor="arrow", exportselection=False)
        note.tag_configure("section", foreground=accent, font=(mono, -13, "bold"), spacing1=11, spacing3=7)
        for line in body.strip().splitlines():
            if line.startswith("## "):
                note.insert("end", line[3:].upper() + "\n", "section")
            elif line:
                note.insert("end", line.replace("**", "").replace(chr(96), "") + "\n")
        note.configure(state="disabled")
        scroll = tk.Scrollbar(panel, command=note.yview, width=10)
        scroll.pack(side="right", fill="y")
        note.configure(yscrollcommand=scroll.set)
        note.pack(fill="both", expand=True, padx=(18, 4))
        self.view = tk.Canvas(root, bg="#070d12", bd=0, highlightthickness=0, takefocus=True)
        self.view.pack(fill="both", expand=True, padx=(22, 0))
        self.surface = self.view.create_image(0, 0, anchor="nw")
        self.view.bind("<Configure>", lambda e: self.render())
        self.view.bind("<ButtonPress-1>", self.click)
        self.view.bind("<Motion>", self.motion)
        self.view.bind("<Leave>", lambda e: self.cancel_hover())
        self.view.bind("<FocusOut>", lambda e: self.cancel_hover())
        self.view.bind("<KeyPress>", self.key)
        root.after(250, self.activate)

    def activate(self):
        # A Python child of a terminal may launch behind it on macOS. Focus once.
        self.root.lift()
        self.view.focus_force()

    def render(self):
        if self.image is None:
            return
        import tkinter as tk
        self.rect = fit(self.image.size, (self.view.winfo_width(), self.view.winfo_height()))
        x, y, w, h = self.rect
        frame = self.image if self.image.size == (w, h) else self.image.resize((w, h))
        # Tk accepts PPM without a platform-specific Pillow/Tk binary bridge.
        pixels = frame if frame.mode == "RGB" else frame.convert("RGB")
        self.photo = tk.PhotoImage(data=f"P6 {w} {h} 255\n".encode() + pixels.tobytes(), format="ppm")
        self.view.coords(self.surface, x, y)
        self.view.itemconfigure(self.surface, image=self.photo)

    def receive(self, packet):
        from PIL import Image
        if "end" in packet:
            self.root.destroy()
            return
        raw = base64.b64decode(packet["png"], validate=True)
        picture = Image.open(io.BytesIO(raw), formats=["PNG"])
        if picture.size != tuple(packet["canvas"]) or max(picture.size) > 4096:
            raise ValueError("Invalid display dimensions")
        picture.load()
        self.image, self.frame = picture, packet["frame"]
        self.render()
        self.busy = False
        remaining = max(0, math.ceil(packet["left"]))
        self.timer.configure(text=f"{remaining//60:02}:{remaining%60:02}")
        self.stats.configure(text=f'{picture.width} × {picture.height}     {packet["step"]} inputs'
                                  f'     {packet["remaining"]} remaining')
        if not self.closing:
            self.status.configure(text="●  Live    /    External controls")

    def enqueue(self, action):
        if self.frame is None or self.closing or self.confirm is not None:
            return
        if self.pending and action["type"] == "type":
            last = self.pending[-1]
            if (last["frame"] == self.frame and last["action"]["type"] == "type"
                    and len(last["action"]["text"]) < 60):
                last["action"]["text"] += action["text"]
                return
        if len(self.pending) >= 12:
            self.status.configure(text="Input queue full. Wait for the game.")
            return
        self.pending.append(dict(frame=self.frame, action=action))

    def cancel_hover(self):
        if self.hover:
            self.root.after_cancel(self.hover)
            self.hover = None

    def point(self, event):
        return None if not self.rect else project(event.x, event.y, self.rect, self.image.size)

    def click(self, event):
        self.cancel_hover()
        self.view.focus_set()
        xy = self.point(event)
        if xy:
            self.enqueue(dict(type="click", x=xy[0], y=xy[1]))

    def motion(self, event):
        self.cancel_hover()
        xy = self.point(event)
        if xy and not event.state & 0x0700 and self.view.focus_get() == self.view:
            self.hover = self.root.after(500, self.enqueue, dict(type="move", x=xy[0], y=xy[1]))

    def key(self, event):
        action = keyboard(event.keysym, event.char, event.state)
        if action:
            self.cancel_hover()
            self.enqueue(action)
            return "break"

    def finish(self):
        if self.closing:
            return
        self.cancel_hover()
        if self.confirm is None:
            def reset():
                self.confirm = None
                self.button.configure(text="Finish", bg="#76e5c3")
            self.confirm = self.root.after(6000, reset)
            self.button.configure(text="Confirm finish", bg="#ffcb89")
            return
        self.root.after_cancel(self.confirm)
        self.closing = True
        self.button.configure(text="Finishing…")
        self.status.configure(text="Waiting for confirmed inputs")

    def pump(self):
        if not self.inbox.empty():
            item = self.inbox.get()
            if isinstance(item, Exception):
                raise item
            self.receive(item)
            if "end" in item:
                return
        # Single flight: a new input skips the refresh delay, never the previous acknowledgement.
        now = time.monotonic()
        if not self.busy and (self.pending or self.closing or now-self.last >= .125):
            if self.pending:
                cmd = self.pending.popleft()
            else:
                cmd = {"finish": True} if self.closing else {"observe": True}
            self.send(cmd)
            self.busy, self.last = True, now
        self.root.after(10, self.pump)


def main():
    import tkinter as tk
    stream = os.fdopen(os.dup(0), "rb")
    instruction = json.loads(stream.readline())["instruction"]
    root = tk.Tk()
    failures = []

    def failed(kind, error, tb):
        failures.append(error)
        root.destroy()

    root.report_callback_exception = failed
    window = Window(root, instruction, lambda cmd: print(json.dumps(cmd), flush=True))

    def read():
        try:
            while True:
                packet = json.loads(stream.readline(8 * 1024 * 1024 + 1))
                window.inbox.put(packet)
                if "end" in packet:
                    return
        except Exception as error:
            window.inbox.put(error)

    threading.Thread(target=read, daemon=True).start()
    root.after(10, window.pump)
    root.mainloop()
    if failures:
        raise failures[0]


if __name__ == "__main__":
    main()
