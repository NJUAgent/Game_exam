"""Spectator rendering of whitelisted observations; never reads native objects.

This is a Game Exam replay view, not an upstream GUI or model image input.
Card art is drawn locally. The bundled DejaVu font retains its upstream license.
"""
from pathlib import Path
from functools import lru_cache
from collections import Counter
import json

import numpy as np
from PIL import Image, ImageDraw, ImageFont

TITLES = {'leduc-holdem': 'LEDUC HOLD’EM', 'limit-holdem': 'LIMIT HOLD’EM',
          'no-limit-holdem': 'NO-LIMIT HOLD’EM', 'gin-rummy': 'GIN RUMMY',
          'uno': 'UNO', 'doudizhu': 'DOUDIZHU'}
INK, GOLD, LIGHT = '#152B32', '#D4B77B', '#F4F0E4'


def describe_action(game, action):
    label = str(action or '—')
    selected = [str(action)] if action else []
    if game == 'gin-rummy' and str(action).isdigit():
        number = int(action)
        if 6 <= number < 110:
            index = number-6 if number < 58 else number-58
            card = 'SHDC'[index//13]+'A23456789TJQK'[index%13]
            label = ('DISCARD ' if number < 58 else 'KNOCK / DISCARD ')+card
            selected = [card]
        else:
            label = {0: 'SCORE SEAT 0', 1: 'SCORE SEAT 1', 2: 'DRAW FROM STOCK',
                     3: 'TAKE DISCARD', 4: 'DECLARE DEAD HAND', 5: 'GIN'}.get(number, label)
    elif game == 'doudizhu' and action:
        ranks = {11: 'J', 12: 'Q', 13: 'K', 14: 'A', 17: '2', 20: 'BJ', 30: 'RJ'}
        try:
            cards = json.loads(action)
            if isinstance(cards, list):
                selected = [ranks.get(v, str(v)) for v in cards]
                label = 'PLAY '+' '.join(selected) if cards else 'PASS'
        except (ValueError, TypeError):
            pass
    elif game == 'no-limit-holdem':
        label = {'CHECK_CALL': 'CHECK / CALL', 'RAISE_HALF_POT': 'RAISE HALF POT',
                 'RAISE_POT': 'RAISE POT', 'ALL_IN': 'ALL IN'}.get(action, label)
    elif game == 'uno' and action:
        color, separator, trait = action.partition('-')
        colors = {'r': 'RED', 'g': 'GREEN', 'b': 'BLUE', 'y': 'YELLOW'}
        traits = {'draw_2': '+2', 'wild_draw_4': 'WILD +4', 'wild': 'WILD',
                  'reverse': 'REVERSE', 'skip': 'SKIP'}
        label = 'PLAY '+traits.get(trait, trait)+' / '+colors.get(color, color) if separator else 'DRAW'
    return label, Counter(selected)


@lru_cache(maxsize=16)
def _font(size):
    paths = [Path(__file__).with_name('assets')/'DejaVuSans.ttf',
             Path('C:/Windows/Fonts/msyh.ttc'),
             Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')]
    path = next((p for p in paths if p.is_file()), None)
    return ImageFont.truetype(str(path), size) if path else ImageFont.load_default()


def render(game, observation, action=None, *, model=None, step=None):
    """Render only data already delivered through the public client boundary."""
    image = Image.new('RGB', (1920, 1080), '#0B171C')
    draw = ImageDraw.Draw(image)
    font = _font

    def text(x, y, value, size=24, fill=LIGHT):
        draw.text((x, y), str(value), font=font(size), fill=fill)

    def panel(box, fill, radius=24, outline=None):
        draw.rounded_rectangle(box, radius, fill=fill, outline=outline, width=2)

    def card(x, y, value=None, w=100, h=144, selected=False):
        panel((x+4, y+7, x+w+4, y+h+7), '#071E20', 12)
        if value is None:
            panel((x, y, x+w, y+h), '#1B3C50', 12, GOLD)
            draw.rectangle((x+8, y+8, x+w-8, y+h-8), outline='#507386', width=2)
            text(x+w//2-14, y+h//2-16, '◆', 25, GOLD)
            return
        value = str(value)
        panel((x, y, x+w, y+h), '#FFFDF6', 12, GOLD if selected else '#D9D7CC')
        if selected:
            draw.rounded_rectangle((x-3, y-3, x+w+3, y+h+3), 14, outline='#F3CF63', width=4)
        if game == 'uno':
            color, _, trait = value.partition('-')
            palette = {'r': '#D84B4B', 'g': '#2B9367', 'b': '#377ECA', 'y': '#D7AD35'}
            wild = trait in {'wild', 'wild_draw_4'}
            fill = '#303B4C' if wild else palette.get(color, '#303B4C')
            panel((x+6, y+6, x+w-6, y+h-6), fill, 9)
            label = {'draw_2': '+2', 'wild_draw_4': '+4', 'wild': 'W',
                     'reverse': '↔', 'skip': '⊘'}.get(trait, trait or value)
            draw.ellipse((x+12, y+32, x+w-12, y+h-32), outline='white', width=3)
            if wild:
                for angle, color_fill in zip(range(0, 360, 90), palette.values()):
                    draw.pieslice((x+15, y+35, x+w-15, y+h-35), angle, angle+90, fill=color_fill)
            text(x+14, y+10, label, 24, 'white')
            text(x+w//2-18, y+h//2-20, label, 32, 'white')
        else:
            suits = {'S': '♠', 'H': '♥', 'D': '♦', 'C': '♣'}
            suit = suits.get(value[:1], '')
            label = value[1:] if suit else value
            color = '#BC3D49' if value[:1] in {'H', 'D'} else INK
            text(x+10, y+8, label, 25, color)
            text(x+w//2-18, y+h//2-23, suit or label, 39 if suit else 27, color)
            text(x+w-33, y+h-36, label, 20, color)

    # Header and table remain fixed so successive frames do not jump around.
    text(48, 23, 'GAME EXAM', 22, GOLD)
    text(48, 62, TITLES.get(game, game.upper()), 38)
    text(940, 27, model or 'RECORDED PUBLIC OBSERVATIONS', 21, '#B6CDC9')
    text(940, 65, 'NATIVE RULES  /  GAME EXAM REPLAY VIEW', 19, GOLD)
    panel((40, 138, 1450, 1000), '#153E36', 58, '#385C4C')
    draw.rounded_rectangle((70, 168, 1420, 970), 44, outline='#53715A', width=2)
    panel((1480, 138, 1880, 1000), '#13252D', 26, '#2B424A')

    state = observation['game'].get('state', {})
    data = observation['game']
    action_label, selection = describe_action(game, action)
    own = state.get('hand', data.get('player_hand_cards', []))
    if isinstance(own, str):
        own = [own]  # Native Leduc exposes one card as a scalar string.
    board = state.get('public_cards') or ([state['public_card']] if state.get('public_card') else [])
    if game == 'uno':
        board = [state['target']] if state.get('target') else []
    if game == 'gin-rummy' and state.get('card_planes'):
        planes = state['card_planes']

        def decode(plane):
            return ['SHDC'[i//13]+'A23456789TJQK'[i%13] for i, v in enumerate(plane) if v]

        own, board = decode(planes[0]), decode(planes[1])
    if game == 'doudizhu':
        names = {11: 'J', 12: 'Q', 13: 'K', 14: 'A', 17: '2', 20: 'BJ', 30: 'RJ'}
        own = [names.get(v, str(v)) for v in own]
        board = [names.get(v, str(v)) for v in data.get('last_move', [])]

    counts = state.get('num_cards', [])
    opponent_count = counts[1] if isinstance(counts, list) and len(counts) > 1 else None
    if game == 'leduc-holdem':
        opponent_count = 1
    elif game == 'gin-rummy':
        opponent_count = 10
    text(110, 193, 'OTHER SEATS' if game == 'doudizhu' else 'OPPONENT', 22, '#BED0BC')
    if game == 'doudizhu':
        others = [(role, count) for role, count in data.get('num_cards_left_dict', {}).items()
                  if role != data.get('player_position')]
        for position, (role, count) in enumerate(others[:2]):
            x = 460+position*460
            text(x, 190, role.replace('_', ' ')+f' / {count}', 19, '#BED0BC')
            for i in range(min(count, 8)):
                card(x+i*24, 232, w=58, h=84)
    else:
        text(110, 227, f'{opponent_count} cards' if opponent_count is not None else 'Private cards concealed', 19, '#94B1A5')
        for i in range(min(opponent_count if opponent_count is not None else 2, 12)):
            card(540+i*36, 200, w=76, h=110)
    label = 'DISCARD / TARGET' if game in {'uno', 'gin-rummy'} else 'PUBLIC TABLE'
    text(110, 398, label, 22, GOLD)
    board = list(board) if isinstance(board, (list, tuple)) else []
    if board:
        spacing = min(107, 840/max(1, len(board)))
        for i, value in enumerate(board[:20]):
            card(int(470+i*spacing), 425, value, w=94, h=136)
    else:
        text(520, 466, 'No public cards', 24, '#8BAE9C')
    chips = state.get('all_chips')
    if chips is not None:
        panel((500, 598, 1080, 658), '#224D40', 20)
        text(526, 612, 'Committed chips: '+str(chips), 23, GOLD)
    elif game == 'gin-rummy':
        text(520, 598, 'Form sets and suited runs. Knock or gin.', 22, '#B1C9B4')
    elif game == 'uno' and state.get('target'):
        color = str(state['target']).partition('-')[0]
        color = {'r': 'RED', 'g': 'GREEN', 'b': 'BLUE', 'y': 'YELLOW'}.get(color, color)
        text(520, 598, 'Active color: '+color, 22, '#B1C9B4')
    text(110, 738, 'CONTROLLED SEAT', 22, GOLD)
    seat = data.get('player_id', data.get('player_position', '—'))
    text(110, 771, f'Seat {seat}', 20, '#AFC7B4')
    own = list(own) if isinstance(own, (list, tuple)) else []
    if game == 'uno' and action and action.partition('-')[2] in {'wild', 'wild_draw_4'}:
        chosen = next((v for v in own if str(v).partition('-')[2] == action.partition('-')[2]), action)
        selection = Counter([str(chosen)])
    spacing = min(108, 1150/max(1, len(own)))
    start = 165 + max(0, (1150-spacing*len(own))/2)
    for i, value in enumerate(own):
        chosen = selection[str(value)] > 0
        if chosen:
            selection[str(value)] -= 1
        card(int(start+i*spacing), 816, value, w=96, h=142, selected=chosen)
    if not own:
        text(520, 846, 'No active hand snapshot', 25, '#92B29F')

    text(1512, 174, 'MATCH PROGRESS', 20, GOLD)
    completed, required = observation['hands_completed'], observation['total_hands']
    text(1512, 214, f'{completed} / {required}', 36)
    text(1512, 266, f'Active hand  {observation["hand_index"]}', 22, '#B8CDD0')
    if step is not None:
        text(1512, 303, f'Client decision  {step}', 21, '#8DA8B0')
    draw.line((1512, 352, 1844, 352), fill='#35505A', width=2)
    text(1512, 383, 'RECORDED ACTION', 20, GOLD)
    for line_index in range(0, min(len(action_label), 90), 23):
        text(1512, 426+line_index//23*32, action_label[line_index:line_index+23], 25)
    text(1512, 560, 'LAST COMPLETED HAND', 20, GOLD)
    result = observation.get('last_result')
    if result:
        payoff = result['native_payoff']
        label = 'POSITIVE PAYOFF' if payoff > 0 else 'ZERO PAYOFF' if payoff == 0 else 'NEGATIVE PAYOFF'
        text(1512, 604, label, 22, '#9BDEB0' if payoff > 0 else '#E1B9A1')
        text(1512, 648, f'{payoff:+.3f}', 40)
        text(1512, 709, f'Hand {result["hand"]}', 22, '#A6C3C5')
    else:
        text(1512, 607, 'Not finished yet', 23, '#95B0BA')
    text(1512, 813, 'HIDDEN INFORMATION', 19, GOLD)
    text(1512, 851, 'Only player-visible data.', 20, '#A7BFC4')
    text(1512, 886, 'No private deal or RNG.', 20, '#A7BFC4')
    text(48, 1026, 'Text-observation evaluation · spectator visualization · not an upstream GUI', 21, '#8CA4AA')
    return np.asarray(image, dtype=np.uint8)
