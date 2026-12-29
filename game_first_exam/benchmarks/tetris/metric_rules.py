"""Validate native Tetris line and reward accounting."""


def validate_metrics(final, instance):
    metrics = final['metrics']
    expected = {'success', 'lines_cleared', 'native_return',
                'rewarded_placements', 'line_clear_score', 'line_clear_counts',
                'terminal_lines_cleared'}
    if set(metrics) != expected:
        raise ValueError('wrong Tetris metric fields')
    for key in ('success', 'lines_cleared', 'rewarded_placements', 'line_clear_score', 'terminal_lines_cleared'):
        if type(metrics[key]) is not int or metrics[key] < 0:
            raise ValueError('invalid Tetris integer metric: ' + key)
    if metrics['success'] not in (0, 1):
        raise ValueError('invalid Tetris success metric')
    if metrics['native_return'] != final['return']:
        raise ValueError('inconsistent native Tetris return')
    if metrics['native_return'] != metrics['rewarded_placements'] + metrics['line_clear_score']:
        raise ValueError('inconsistent native Tetris reward accounting')
    counts = metrics['line_clear_counts']
    if (not isinstance(counts, list) or len(counts) != 5
            or any(type(c) is not int or c < 0 for c in counts)):
        raise ValueError('invalid Tetris line-clear histogram')
    terminal_lines = metrics['terminal_lines_cleared']
    if terminal_lines > 4 or (terminal_lines and not final['terminated']):
        raise ValueError('invalid Tetris terminal line-clear count')
    if sum(counts) != metrics['rewarded_placements']:
        raise ValueError('Tetris histogram disagrees with placements')
    if sum(i * c for i, c in enumerate(counts)) + terminal_lines != metrics['lines_cleared']:
        raise ValueError('Tetris lines disagree with placement histogram')
    if instance['board_width'] * sum(i * i * c for i, c in enumerate(counts)) != metrics['line_clear_score']:
        raise ValueError('Tetris histogram disagrees with native line reward')
    success = metrics['lines_cleared'] >= instance['target_lines']
    if metrics['success'] != int(success) or final['success'] != (success and not final['sim_error']):
        raise ValueError('inconsistent Tetris target success')
    if final['steps'] == 0 and (any(metrics[key] for key in expected - {'line_clear_counts'}) or any(counts)):
        raise ValueError('Tetris metrics without an action')
    if final['truncated']:
        raise ValueError('Tetris declared no native truncation')
