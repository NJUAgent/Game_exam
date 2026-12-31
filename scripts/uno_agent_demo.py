"""Automatically replay public UNO observations from a native Harbor trial.

Requires the collected episode.jsonl and the original Harbor job config.json.
Does not run a substitute policy or read private initialization fields.
"""
import argparse
import json
from pathlib import Path


def load(episode, config):
    agents = json.loads(Path(config).read_text(encoding='utf-8'))['agents']
    if len(agents) != 1 or agents[0].get('name') in {'oracle', 'nop'}:
        raise ValueError('Choose a single real model agent trial')
    model = agents[0].get('model_name')
    if not model:
        raise ValueError('Missing original Harbor model identity')
    frames, actions = [], {}
    with Path(episode).open(encoding='utf-8') as stream:
        for line in stream:
            event = json.loads(line)
            if event.get('event') == 'observation':
                obs = event['observation']
                data = obs.get('game', {})
                if 'hand_index' not in obs or not ('state' in data or 'player_hand_cards' in data):
                    raise ValueError('Expected native card match public observations')
                frames.append((event['step'], obs))
            elif event.get('event') == 'step':
                actions[event['step'] - 1] = event['action']
    if not frames or [step for step, _ in frames] != list(range(len(frames))):
        raise ValueError('Missing or non-contiguous public observations')
    for step, obs in frames[:-1]:
        if actions.get(step) not in obs['game']['legal_actions']:
            raise ValueError('Recorded action does not match public legal actions')
    return str(model), frames, actions


def export_video(model, frames, actions, output):
    """Render the actual public trace, without simulating replacement moves."""
    import imageio.v2 as imageio
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont

    candidates = [Path('C:/Windows/Fonts/msyh.ttc'),
                  Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'),
                  Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')]
    font_path = next((p for p in candidates if p.is_file()), None)

    def font(size):
        return ImageFont.truetype(str(font_path), size) if font_path else ImageFont.load_default()

    colors = {'r': '#D74747', 'g': '#29865A', 'b': '#387ECA', 'y': '#C79924'}
    traits = {'skip': '跳过', 'reverse': '反转', 'draw_2': '+2',
              'wild': '变色', 'wild_draw_4': '+4', 'draw': '抓牌'}
    color_names = {'r': '红', 'g': '绿', 'b': '蓝', 'y': '黄'}

    def card(draw, value, box, selected=False, back=False):
        value = str(value)
        color, _, trait = value.partition('-')
        if not trait:
            trait = value
        fill = '#23445C' if back else colors.get(color, '#343C44')
        draw.rounded_rectangle(box, radius=12, fill=fill,
                               outline='#F5F4CB' if selected else '#B6C9BF', width=5 if selected else 2)
        if not back:
            label = traits.get(trait, trait)
            size = 31 if box[3]-box[1] > 120 else 24
            bounds = draw.textbbox((0, 0), label, font=font(size))
            draw.text(((box[0]+box[2]-(bounds[2]-bounds[0]))/2,
                       (box[1]+box[3]-(bounds[3]-bounds[1]))/2-8), label,
                      font=font(size), fill='white')
            draw.text((box[0]+10, box[1]+8), color_names.get(color, '万能'), font=font(16), fill='white')

    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    preview = output.with_suffix('.png')
    with imageio.get_writer(str(output), fps=12, codec='libx264',
                            ffmpeg_params=['-preset', 'fast', '-threads', '2']) as writer:
        for index, (step, obs) in enumerate(frames):
            image = Image.new('RGB', (1280, 720), '#102E27')
            draw = ImageDraw.Draw(image)
            draw.text((48, 26), 'UNO · 真实评测 Agent 自动演示', font=font(32), fill='#F3F6ED')
            draw.text((48, 79), f'{model}  /  Harbor Codex', font=font(23), fill='#A9D8C4')
            draw.text((48, 121), f'第 {obs["hand_index"]} 局    已完成 {obs["hands_completed"]}/{obs["total_hands"]} 局    决策 {step}',
                      font=font(21), fill='#D3E1D8')
            game = obs['game']
            state = game['state']
            last = obs.get('last_result')
            finished = index == len(frames)-1 and bool(last)
            counts = state.get('num_cards', [])
            opponent = counts[1] if isinstance(counts, list) and len(counts) > 1 else '?'
            opponent_label = '对手（下一局）' if finished else '对手'
            draw.text((52, 194), f'{opponent_label} · {opponent} 张', font=font(23), fill='#D3E1D8')
            for n in range(min(opponent if isinstance(opponent, int) else 0, 14)):
                card(draw, '', (58+n*14, 237, 100+n*14, 305), back=True)
            action = actions.get(step)
            if not finished:
                draw.text((518, 178), '当前桌面牌', font=font(21), fill='#D3E1D8')
                card(draw, state.get('target', '?'), (520, 216, 640, 380))
                draw.rounded_rectangle((798, 192, 1230, 370), radius=18, fill='#1F4438')
                draw.text((826, 215), 'Agent 记录动作', font=font(22), fill='#AAD7BE')
                draw.text((826, 264), traits.get(action, action) if action else '轨迹截取结束',
                          font=font(26), fill='#F7EDBC')
            hand = state.get('hand', [])
            hand_label = '自动进入下一局 · 初始手牌' if finished else 'Agent 当时可见的手牌'
            draw.text((48, 410), f'{hand_label} · {len(hand)} 张', font=font(23), fill='#D3E1D8')
            per_row = min(12, max(1, len(hand)))
            width, height = (90, 142) if len(hand) <= 12 else (82, 94)
            start = (1280-per_row*(width+8)+8)//2
            for n, value in enumerate(hand):
                x = start+(n % per_row)*(width+8)
                y = 454+(n//per_row)*(height+9)
                chosen = value == action or (str(value).split('-', 1)[-1] in {'wild', 'wild_draw_4'}
                                             and action and str(value).split('-', 1)[-1] == action.split('-', 1)[-1])
                card(draw, value, (x, y, x+width, y+height), bool(chosen))
            if finished:
                outcome = '胜' if last.get('won') else '负'
                draw.rounded_rectangle((350, 200, 1230, 376), radius=18, fill='#244F3E', outline='#D6D994', width=2)
                draw.text((385, 231), f'第 {last["hand"]} 局结束：{outcome}    原生奖励 {last["native_payoff"]:+g}',
                          font=font(29), fill='#F7EDBC')
                draw.text((385, 295), '此视频展示真实首局；完整成绩见评测报告', font=font(23), fill='#D3E1D8')
            draw.text((48, 672), '根据真实文字观测生成回放 · 不显示隐藏手牌 · 不生成替代动作', font=font(19), fill='#A9C4B7')
            if index == min(3, len(frames)-1):
                image.save(preview)
            duration = 3 if index == 0 else 4 if index == len(frames)-1 else 1.3
            array = np.asarray(image)
            for _ in range(round(duration*12)):
                writer.append_data(array)
    print(f'Video: {output}\nPreview: {preview}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode', type=Path)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--validate-only', action='store_true')
    parser.add_argument('--video', type=Path, help='Export an automatic MP4 replay instead of opening the window')
    args = parser.parse_args()
    model, frames, actions = load(args.episode, args.config)
    if args.validate_only:
        print(f'{model}: {len(frames)} public observations, {len(actions)} recorded actions')
        return
    if args.video:
        export_video(model, frames, actions, args.video)
        return
    import tkinter as tk
    window = tk.Tk()
    window.title('UNO · 评测 Agent 自动回放')
    window.geometry('1040x700')
    window.configure(bg='#12352d')
    heading = tk.Label(window, fg='white', bg='#12352d', font=('Microsoft YaHei', 17))
    heading.pack(pady=15)
    table = tk.Label(window, fg='white', bg='#12352d', font=('Microsoft YaHei', 14))
    table.pack(pady=8)
    cards = tk.Frame(window, bg='#12352d')
    cards.pack(fill='x', padx=25, pady=15)
    body = tk.Text(window, font=('Microsoft YaHei', 13), wrap='word', padx=20, pady=18)
    body.pack(fill='both', expand=True, padx=25)
    index, playing = 0, True
    speed = tk.DoubleVar(value=1.2)
    controls = tk.Frame(window)
    controls.pack(fill='x', padx=25, pady=12)

    def render():
        step, obs = frames[index]
        game = obs['game']
        state = game['state']
        heading.config(text=f'{model}  ·  第 {obs["hand_index"]}/{obs["total_hands"]} 局  ·  决策 {step}')
        table.config(text=f'桌面牌：{state.get("target")}    各玩家剩余牌数：{state.get("num_cards")}')
        for widget in cards.winfo_children():
            widget.destroy()
        palette = {'r':'#c93838', 'g':'#28744b', 'b':'#246bc4', 'y':'#ddad28'}
        for position, card in enumerate(state.get('hand', [])):
            label = str(card)
            tk.Label(cards, text=label, bg=palette.get(label[:1], '#252525'), fg='white',
                     font=('Arial', 13, 'bold'), padx=8, pady=18, relief='ridge', bd=2).grid(
                         row=position//12, column=position%12, padx=3, pady=4)
        body.config(state='normal')
        body.delete('1.0', 'end')
        body.insert('end', '评测原始轨迹自动回放\n仅展示 agent 当时可见的信息；对手手牌不公开。\n\n')
        body.insert('end', 'Agent 实际动作：' + str(actions.get(step, '轨迹结束')))
        body.insert('end', '\n\n最近公开行动（玩家编号、动作）：\n')
        for action in game.get('action_history', [])[-10:]:
            body.insert('end', json.dumps(action, ensure_ascii=False)+'\n')
        if obs.get('last_result'):
            body.insert('end', '\n\n上一局结果：' + json.dumps(obs['last_result'], ensure_ascii=False))
        body.config(state='disabled')

    def tick():
        nonlocal index
        if playing and index < len(frames)-1:
            index += 1
            render()
        window.after(max(100, int(speed.get()*1000)), tick)

    def toggle():
        nonlocal playing
        playing = not playing
        pause.config(text='暂停' if playing else '继续')

    def restart():
        nonlocal index
        index = 0
        render()

    pause = tk.Button(controls, text='暂停', command=toggle)
    pause.pack(side='left')
    tk.Button(controls, text='从头播放', command=restart).pack(side='left', padx=12)
    tk.Scale(controls, variable=speed, from_=0.2, to=3, resolution=0.2,
             orient='horizontal', label='每步秒数').pack(side='right')
    render()
    window.after(1200, tick)
    window.mainloop()


if __name__ == '__main__':
    main()
