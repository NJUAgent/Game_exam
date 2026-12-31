"""Validate sealed native JAX outcomes without pretending to replay the engine."""
import math
def validate_metrics(final,instance):
 m=final['metrics']
 if type(m['success'])is not int or m['success']not in (0,1)or final['success']!=bool(m['success']):raise ValueError('invalid native win')
 if type(m['native_steps'])is not int or m['native_steps']!=final['steps']:raise ValueError('inconsistent native step count')
 if final['terminated']!=bool(m['success'])or final['truncated']:raise ValueError('unexpected native terminal/truncation')
 if type(m['native_return'])not in (int,float)or not math.isfinite(m['native_return'])or not math.isclose(m['native_return'],final['return']):raise ValueError('inconsistent native reward')
 if type(m['native_restart'])is not bool or type(m['native_score'])is not int:raise ValueError('invalid native game metrics')
