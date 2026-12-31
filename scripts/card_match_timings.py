"""Derive per-hand durations from trusted, timestamped public game events.

Wall intervals include agent thinking, IPC, rendering and handover. Adapter time
contains only native step/opponent progression and next-hand initialization.
An incomplete hand is not treated as a completed timing sample. Legacy traces
without timestamps are rejected; no equal-duration estimates are invented.
"""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import mean, median


def collect(episode):
    with Path(episode).open(encoding='utf-8') as stream:
        return collect_events(stream)


def collect_events(stream):
    rows = []
    completed = 0
    boundary = 0.0
    simulation = 0.0
    first_step = 0
    saw_initial = False
    last_elapsed = 0.0
    for line in stream:
        event = json.loads(line)
        if event.get('event') == 'step':
            value = event.get('adapter_step_seconds')
            if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                raise ValueError('Missing trusted adapter timing; legacy traces cannot supply per-hand durations')
            simulation += value
        if event.get('event') != 'observation':
            continue
        elapsed = event.get('elapsed_seconds')
        if type(elapsed) not in (int, float) or not math.isfinite(elapsed) or elapsed < last_elapsed:
            raise ValueError('Missing or nonmonotonic trusted observation timestamp')
        last_elapsed = elapsed
        obs = event['observation']
        count = obs['hands_completed']
        if not saw_initial:
            if count != 0 or event['step'] != 0:
                raise ValueError('Timing trace must begin before the first hand')
            saw_initial = True
        if count == completed:
            continue
        if count != completed + 1 or obs['last_result']['hand'] != count:
            raise ValueError('Missing hand boundary')
        result = obs['last_result']
        rows.append({'hand': count, 'start_elapsed_seconds': boundary,
                     'end_elapsed_seconds': elapsed, 'wall_seconds': elapsed-boundary,
                     'adapter_step_seconds': simulation,
                     'client_decisions': event['step']-first_step,
                     'native_steps': result['native_steps'],
                     'native_payoff': result['native_payoff']})
        completed, boundary, first_step, simulation = count, elapsed, event['step'], 0.0
    if not saw_initial:
        raise ValueError('No public match observations')
    values = [row['wall_seconds'] for row in rows]
    ordered = sorted(values)
    summary = {'completed_hands': len(rows), 'mean_wall_seconds': mean(values) if values else None,
               'median_wall_seconds': median(values) if values else None,
               'p95_wall_seconds': ordered[max(0, math.ceil(.95*len(ordered))-1)] if ordered else None,
               'sum_wall_seconds': sum(values), 'sum_adapter_step_seconds': sum(r['adapter_step_seconds'] for r in rows),
               'active_hand_elapsed_seconds': last_elapsed-boundary,
               'clock': 'trusted service monotonic seconds since first interaction',
               'boundary': 'public observation after native completion and handover/rendering'}
    return rows, summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('episode', type=Path)
    parser.add_argument('--output', type=Path, required=True, help='Directory outside the public repository')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.output.resolve().is_relative_to(root):
        parser.error('Keep generated timing reports outside the public repository')
    rows, summary = collect(args.episode)
    args.output.mkdir(parents=True, exist_ok=True)
    if rows:
        with (args.output/'hand-timings.csv').open('w', encoding='utf-8', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    (args.output/'timing-summary.json').write_text(json.dumps(summary, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(summary))


if __name__ == '__main__':
    main()
