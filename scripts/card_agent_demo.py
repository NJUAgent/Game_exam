"""Export an automatic card-table demo of actual native Harbor agent actions.

Consumes only public observations/actions plus the original model identity.
This is a spectator replay view, not an upstream GUI or image-input evaluation.
"""
import argparse
import importlib.util
from pathlib import Path

from uno_agent_demo import load


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode', type=Path)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--game', choices=['leduc-holdem', 'limit-holdem', 'no-limit-holdem',
                                         'gin-rummy', 'uno', 'doudizhu'], required=True)
    parser.add_argument('--video', type=Path, required=True)
    parser.add_argument('--hands', type=int, default=1)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.video.resolve().is_relative_to(root):
        parser.error('Keep generated demos outside the public repository')
    if args.hands < 1:
        parser.error('--hands must be positive')
    model, frames, actions = load(args.episode, args.config)
    spec = importlib.util.spec_from_file_location('card_replay_renderer',
        root/'game_first_exam/benchmarks/llm4cardgame_match/card_renderer.py')
    renderer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(renderer)
    import imageio.v2 as imageio
    from PIL import Image
    args.video.parent.mkdir(parents=True, exist_ok=True)
    used = 0
    with imageio.get_writer(str(args.video), fps=12, codec='libx264', macro_block_size=1,
                            ffmpeg_params=['-preset', 'fast', '-threads', '2']) as writer:
        for step, obs in frames:
            frame = renderer.render(args.game, obs, actions.get(step), model=model, step=step)
            repeats = 28 if obs['hands_completed'] >= args.hands else 16
            for _ in range(repeats):
                writer.append_data(frame)
            if used == 0:
                Image.fromarray(frame).save(args.video.with_suffix('.png'))
            used += 1
            if obs['hands_completed'] >= args.hands:
                break
    print(f'Exported {used} actual public observation frames to {args.video}')


if __name__ == '__main__':
    main()
