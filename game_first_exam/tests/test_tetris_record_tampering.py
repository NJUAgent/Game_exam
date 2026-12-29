"""Offline regression for collected Tetris records; run in the pinned native test environment."""
import copy,json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'game_first_exam/benchmarks/tetris'),str(root/'game_first_exam/runtime')]
from config_schema import register_instance_schema
import instance_schema
register_instance_schema(instance_schema)
from grade import grade
from metric_rules import validate_metrics
job=Path(sys.argv[1])
for t in sorted((root/'game_first_exam/tasks/tetris').glob('*standard')):
 cfg=json.loads((t/'tests/instance.json').read_bytes())
 trial=next(job.glob(t.name+'__*/artifacts/data/final.json'))
 final=json.loads(trial.read_bytes())
 assert grade(final,cfg,validate_metrics)['result_valid']
 bad=copy.deepcopy(final);bad['metrics']['lines_cleared']+=1
 try:
  result=grade(bad,cfg,validate_metrics)
 except ValueError:pass
 else:assert not result['result_valid'],t.name
 print(t.name,final['metrics']['lines_cleared'],'->',bad['metrics']['lines_cleared'],'rejected')
