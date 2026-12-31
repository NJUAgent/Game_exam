"""Verify single-room Pyleste objectives against sealed cart and budget evidence."""


def validate_metrics(final, instance):
    m = final['metrics']
    frames = m.get('native_frames')
    limit = instance['max_steps']
    start = instance['level_id']
    end = m.get('final_level_id')
    delay = m.get('delay_restart')
    if (type(frames) is not int or frames != final['steps'] or not 0 <= frames <= limit
            or type(m.get('exam_frame_limit')) is not int or m['exam_frame_limit'] != limit):
        raise ValueError('invalid Pyleste frame count or exam limit')
    if (type(m.get('start_level_id')) is not int or m['start_level_id'] != start
            or type(end) is not int or end not in (start, start + 1)
            or m.get('room_source') != ('custom' if instance['custom_map'] else 'native')):
        raise ValueError('invalid Pyleste room evidence')
    if type(delay) is not int or delay not in (0, 15):
        raise ValueError('invalid restart countdown')
    outcome = 'dead' if delay else 'exited' if end == start + 1 else None
    if 'outcome' not in m or m['outcome'] != outcome:
        raise ValueError('outcome disagrees with room transition or death')
    if final['terminated'] or final['truncated']:
        raise ValueError('Pyleste has no native terminal or truncation flags')
    if outcome is not None:
        if frames == 0 or final['reason'] != 'policy_stop':
            raise ValueError('room exit or death must end the exam at the event')
    elif frames == limit:
        if final['reason'] != 'step_limit':
            raise ValueError('the exam frame limit must be recorded as a step limit')
    elif final['reason'] not in ('agent_finished', 'time_limit'):
        raise ValueError('unexpected Pyleste cutoff')

    success = int(outcome == 'exited')
    if (type(m.get('success')) is not int or m['success'] != success
            or final['success'] is not bool(success)
            or type(m.get('completion_score')) is not int or m['completion_score'] != 100 * success
            or type(final['return']) not in (int, float) or final['return'] != success):
        raise ValueError('invalid Pyleste completion score or exit reward')
    if success:
        if type(m.get('exit_frames')) is not int or m['exit_frames'] != frames:
            raise ValueError('exit duration disagrees with the accepted frame count')
    elif m.get('exit_frames') is not None:
        raise ValueError('failure cannot report a successful exit duration')
