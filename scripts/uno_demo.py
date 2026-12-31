"""Play native RLCard UNO against a random opponent in a local desktop window.

The window uses the public client; a separate loopback process runs the engine.
This human demo is not a Harbor container isolation test or a model evaluation.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'game_first_exam/runtime'), str(ROOT/'shared/connection'), str(ROOT/'scripts')]


def serve(ready):
    from game_schemas import register_schemas
    register_schemas()
    for name, relative in [('single_hand', 'llm4cardgame'), ('uno_demo_match', 'llm4cardgame_match')]:
        spec = importlib.util.spec_from_file_location(name, ROOT/f'game_first_exam/benchmarks/{relative}/adapter.py')
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    from server import Game, Handler, HTTPServer
    import threading
    config = json.loads((ROOT/'game_first_exam/tasks/llm4cardgame-match/llm4cardgame-match-uno-i01-standard/tests/instance.json').read_text())
    config['hands'] = 1
    game = Game.open(module.Adapter, config, None, ready.parent/'evidence', wall_clock=14400)
    if game.final is not None:
        raise RuntimeError('UNO service initialization failed')

    class DemoHandler(Handler):
        def do_POST(self):
            if self.path == '/demo-stop':
                self.reply(200, {'closed': True})
                threading.Thread(target=self.server.shutdown, daemon=True).start()
            else:
                super().do_POST()

    server = HTTPServer(('127.0.0.1', 0), DemoHandler)
    server.game = game
    ready.write_text(json.dumps({'url': 'http://127.0.0.1:%d' % server.server_port}))
    try:
        server.serve_forever(poll_interval=.1)
    finally:
        game.close()
        server.server_close()


class Session:
    def __init__(self):
        from game_client import GameClient
        self.directory = tempfile.TemporaryDirectory(prefix='game-exam-uno-demo-')
        ready = Path(self.directory.name)/'ready.json'
        self.process = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), '--server', str(ready)],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        for _ in range(300):
            if ready.is_file():
                self.client = GameClient(json.loads(ready.read_text())['url'], startup_timeout=5)
                self.obs = self.client.observe()
                return
            if self.process.poll() is not None:
                self.close()
                raise RuntimeError('UNO service exited during startup; check native dependencies.')
            time.sleep(.1)
        self.close()
        raise RuntimeError('UNO service did not become ready in 30 seconds.')

    def close(self):
        if hasattr(self, 'client') and self.process.poll() is None:
            try:
                self.client.request('/demo-stop', {})
                self.process.wait(timeout=8)
            except Exception:
                self.process.terminate()
                self.process.wait(timeout=5)
        elif self.process.poll() is None:
            self.process.terminate()
            self.process.wait(timeout=5)
        self.directory.cleanup()


COLORS = {'r': '#e44d61', 'g': '#23a57c', 'b': '#4585e5', 'y': '#efc54b'}
NAMES = {'skip': '跳过', 'reverse': '反转', 'draw_2': '+2', 'wild': '变色', 'wild_draw_4': '+4'}


def play():
    import tkinter as tk
    from tkinter import messagebox
    root = tk.Tk()
    root.title('UNO · Game Exam Demo')
    root.geometry('1080x790')
    root.minsize(860, 670)
    root.configure(bg='#0b1423')
    font = 'Microsoft YaHei UI' if sys.platform == 'win32' else 'sans-serif'
    state = {'session': None, 'busy': False}

    def label(parent, text, size=12, color='#e9eff8', **kw):
        return tk.Label(parent, text=text, font=(font, size), bg=parent['bg'], fg=color, **kw)

    top = tk.Frame(root, bg='#0b1423', padx=28, pady=20)
    top.pack(fill='x')
    label(top, 'UNO', 30).pack(side='left')
    label(top, '  你 vs 随机对手', 12, '#a6b9d2').pack(side='left', pady=(14, 0))
    new_button = tk.Button(top, text='新开一局', font=(font, 11), bg='#21334c', fg='white',
                           activebackground='#304b6a', activeforeground='white', bd=0, padx=18, pady=9)
    new_button.pack(side='right')
    arena = tk.Frame(root, bg='#142339', padx=24, pady=18)
    arena.pack(fill='x', padx=28)
    opponent = label(arena, '对手手牌', 13, '#bfd0e5')
    opponent.pack()
    backs = tk.Canvas(arena, width=390, height=78, bg='#142339', highlightthickness=0)
    backs.pack(pady=8)
    middle = tk.Frame(arena, bg='#142339')
    middle.pack()
    target = tk.Canvas(middle, width=106, height=144, bg='#142339', highlightthickness=0)
    target.pack(side='left', padx=26)
    status_box = tk.Frame(middle, bg='#142339')
    status_box.pack(side='left', padx=18)
    status = label(status_box, '准备牌局…', 21)
    status.pack(anchor='w')
    detail = label(status_box, '', 11, '#a6b9d2')
    detail.pack(anchor='w', pady=10)
    draw_button = tk.Button(status_box, text='摸一张牌', font=(font, 12), bg='#304b6a', fg='white',
                            activebackground='#3b5d83', activeforeground='white', bd=0, padx=20, pady=10)
    draw_button.pack(anchor='w')
    hand_heading = tk.Frame(root, bg='#0b1423', padx=28, pady=16)
    hand_heading.pack(fill='x')
    hand_title = label(hand_heading, '你的手牌', 15)
    hand_title.pack(side='left')
    label(hand_heading, '亮边的牌可以出 · 万能牌点击后选择颜色', 10, '#91a8c6').pack(side='right')
    holder = tk.Frame(root, bg='#0b1423')
    holder.pack(fill='both', expand=True, padx=28)
    hand_canvas = tk.Canvas(holder, bg='#0b1423', highlightthickness=0)
    scroll = tk.Scrollbar(holder, orient='vertical', command=hand_canvas.yview)
    hand_canvas.configure(yscrollcommand=scroll.set)
    scroll.pack(side='right', fill='y')
    hand_canvas.pack(side='left', fill='both', expand=True)
    hand = tk.Frame(hand_canvas, bg='#0b1423')
    hand_canvas.create_window((0, 0), window=hand, anchor='nw')
    hand.bind('<Configure>', lambda event: hand_canvas.configure(scrollregion=hand_canvas.bbox('all')))
    footer = label(root, '无需看到对手的手牌，也可以判断下一步。', 10, '#7e96b5')
    footer.pack(pady=14)

    def draw_card(canvas, card, back=False):
        canvas.delete('all')
        color, _, trait = card.partition('-')
        fill = '#253c5d' if back else COLORS.get(color, '#6658a4')
        canvas.create_rectangle(7, 7, 99, 137, fill=fill, outline='#e7eefb', width=2)
        canvas.create_oval(17, 34, 89, 112, fill='#f2f5fa', outline='')
        text = 'UNO' if back else NAMES.get(trait, trait)
        canvas.create_text(53, 73, text=text, fill='#172237', font=(font, 23, 'bold'))
        if not back:
            canvas.create_text(19, 22, text=text, fill='#172237' if color == 'y' else 'white',
                               font=(font, 11, 'bold'), anchor='w')

    def refresh():
        obs = state['session'].obs
        match = obs['observation']
        data = match['game']
        for widget in hand.winfo_children():
            widget.destroy()
        backs.delete('all')
        if obs['done']:
            won = bool(match['last_result'] and match['last_result']['won'])
            status.config(text='你赢了！' if won else '对手赢了这一局', fg='#62d8ad' if won else '#f1c86b')
            detail.config(text='再开一局，试试另一种出牌节奏。')
            opponent.config(text='本局已结束')
            target.delete('all')
            target.create_text(53, 72, text='UNO', fill='#93aac8', font=(font, 22, 'bold'))
            hand_title.config(text='对局结算')
            label(hand, '点击右上角「新开一局」重新发牌。', 13, '#a6b9d2').pack(pady=20)
            draw_button.config(state='disabled')
            return
        cards = data['state']['hand']
        count = data['state']['num_cards'][1]
        opponent.config(text=f'对手还剩 {count} 张牌')
        for i in range(min(count, 10)):
            x = 34+i*29
            backs.create_rectangle(x, 6, x+46, 70, fill='#294b74', outline='#6b90b8', width=1)
            backs.create_text(x+23, 38, text='U', fill='#bbd5f4', font=(font, 13, 'bold'))
        draw_card(target, data['state']['target'])
        status.config(text='轮到你出牌', fg='#e9eff8')
        detail.config(text=f'桌面牌在左侧 · 你已行动 {obs["step"]} 次')
        hand_title.config(text=f'你的手牌 · {len(cards)} 张')
        legal = data['legal_actions']
        draw_button.config(state='normal' if 'draw' in legal else 'disabled')
        for index, card in enumerate(cards):
            color, _, trait = card.partition('-')
            wild = trait in {'wild', 'wild_draw_4'}
            choices = [a for a in legal if a.endswith('-'+trait)] if wild else ([card] if card in legal else [])
            border = '#d6f6ff' if choices else '#28364c'
            shell = tk.Frame(hand, bg=border, padx=2, pady=2)
            shell.grid(row=index//10, column=index%10, padx=5, pady=6)
            button = tk.Button(shell, text=NAMES.get(trait, trait), width=5, height=4,
                font=(font, 15, 'bold'), bg='#6658a4' if wild else COLORS.get(color, '#6658a4'),
                fg='#142035' if color=='y' and not wild else 'white', bd=0, relief='flat',
                disabledforeground='#8190a5', state='normal' if choices else 'disabled')
            button.configure(command=lambda choices=choices, wild=wild: choose_wild(choices) if wild else move(choices[0]))
            button.pack()

    def move(action):
        if state['busy']:
            return
        state['busy'] = True
        status.config(text='正在出牌…')
        root.update_idletasks()
        try:
            session = state['session']
            session.obs = session.client.step(action, expected_step=session.obs['step'])
            refresh()
        except Exception as exc:
            messagebox.showerror('出牌未完成', str(exc))
            state['session'].obs = state['session'].client.observe()
            refresh()
        finally:
            state['busy'] = False

    def choose_wild(choices):
        popup = tk.Toplevel(root)
        popup.title('选择下一种颜色')
        popup.configure(bg='#142339')
        popup.resizable(False, False)
        label(popup, '你想切换到哪种颜色？', 14).pack(padx=20, pady=18)
        options = tk.Frame(popup, bg='#142339')
        options.pack(padx=18, pady=(0, 20))
        for action in choices:
            color = action[0]
            def select(action=action):
                popup.destroy()
                move(action)
            tk.Button(options, text={'r':'红色','g':'绿色','b':'蓝色','y':'黄色'}[color],
                bg=COLORS[color], fg='#142035' if color=='y' else 'white',
                font=(font, 12, 'bold'), bd=0, padx=15, pady=15, command=select).pack(side='left', padx=4)
        popup.transient(root)
        popup.grab_set()

    def new_game():
        if state['busy']:
            return
        state['busy'] = True
        new_button.config(state='disabled')
        status.config(text='正在发牌…')
        root.update_idletasks()
        try:
            if state['session']:
                state['session'].close()
            state['session'] = Session()
            refresh()
        except Exception as exc:
            messagebox.showerror('无法启动 UNO', str(exc))
        finally:
            state['busy'] = False
            new_button.config(state='normal')

    def close():
        if state['session']:
            state['session'].close()
        root.destroy()

    draw_button.config(command=lambda: move('draw'))
    new_button.config(command=new_game)
    root.protocol('WM_DELETE_WINDOW', close)
    root.after(100, new_game)
    root.mainloop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--server', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('--smoke-test', action='store_true', help='Play a whole hand through the public client without opening a window')
    args = parser.parse_args()
    if args.server:
        serve(args.server)
    elif args.smoke_test:
        session = Session()
        try:
            for _ in range(1000):
                if session.obs['done']:
                    break
                action = session.obs['observation']['game']['legal_actions'][0]
                session.obs = session.client.step(action, expected_step=session.obs['step'])
            assert session.obs['done']
            print('UNO demo: one complete native hand through separate server and public client; no model calls.')
        finally:
            session.close()
    else:
        play()


if __name__ == '__main__':
    main()
