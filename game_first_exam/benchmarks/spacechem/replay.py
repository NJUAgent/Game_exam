"""Render a selected verified CE design as an original motion diagram."""
import argparse
import json
from pathlib import Path

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw
from simulation import load


def render(sim, score, output):
    width, height = 960, 336
    reactors = list(sim.reactors)
    cols = min(3, max(1, len(reactors)))
    rows = max(1, (len(reactors)+cols-1)//cols)
    stride = max(1, (score[0]+599)//600)
    with imageio.get_writer(output, fps=12, codec='libx264', macro_block_size=1) as video:
        def plot(s, last=False):
            if not last and (s.cycle-1) % stride:
                return
            image = Image.new('RGB', (width, height*rows+112), '#101929')
            d = ImageDraw.Draw(image)
            progress = '   '.join(f'{o.current_count}/{o.target_count}' for o in s.outputs)
            d.text((30, 14), s.level.name, font_size=24)
            d.text((30, 52), f'Cycle {max(0,s.cycle-1)} / {score[0]}     Output {progress}',
                   font_size=18, fill='#8ce4dc')
            for n, reactor in enumerate(reactors):
                x = (width-cols*320)//2 + n%cols*320 + 22
                y = 132 + n//cols*height
                d.text((x-10, y-38), f'Reactor {n+1}', font_size=16)
                for i in range(10):
                    for j in range(8):
                        cx, cy = x+29*i, y+29*j
                        d.rounded_rectangle((cx-13, cy-13, cx+13, cy+13), 4, '#21334b')
                for mol in reactor.molecules:
                    for pos, atom in mol.atom_map.items():
                        cx, cy = x+29*pos.col, y+29*pos.row
                        for direction, order in atom.bonds.items():
                            end = pos + direction
                            d.line((cx, cy, x+29*end.col, y+29*end.row), '#7a9cbb', order*2)
                    for pos, atom in mol.atom_map.items():
                        cx, cy = x+29*pos.col, y+29*pos.row
                        d.ellipse((cx-10, cy-10, cx+10, cy+10), '#f9dc9d')
                        d.text((cx, cy), atom.element.symbol, anchor='mm', fill='#111a26', font_size=13)
                for k, w in enumerate(reactor.waldos):
                    cx, cy = x+29*w.position.col, y+29*w.position.row
                    r = 14-k*2
                    d.rectangle((cx-r, cy-r, cx+r, cy+r), outline=['#fe7c80','#63def1'][k], width=2)
            pipes = [p for c in s.components for p in c.out_pipes if p]
            for j, pipe in enumerate(pipes[:12]):
                x, y = 22 + j%3*316, height*rows-10+j//3*21
                cells = pipe.to_list(s.cycle)
                d.text((x, y), f'P{j+1}', font_size=12)
                for k, m in enumerate(cells):
                    cx = x+32+k*248/len(cells)
                    d.rectangle((cx,y+3,cx+max(1,232/len(cells)),y+11),fill='#63def1' if m else '#2d4261')
            for _ in range(12 if last else 1):
                video.append_data(np.asarray(image))

        actual = sim.run(hash_states=0, max_cycles=score[0], cycle_handler=plot)
        if list(actual) != score:
            raise ValueError('Playback differs from verified score')
        plot(sim, last=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('final', type=Path)
    parser.add_argument('output')
    parser.add_argument('--index', type=int, default=0)
    args = parser.parse_args()
    final = json.loads(args.final.read_text())
    row = final['metrics']['designs'][args.index]
    render(load(final['env_id'], row['ce']), row['score'], args.output)
