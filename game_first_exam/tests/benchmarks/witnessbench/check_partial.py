from pathlib import Path
import json,sys
x=Path('game_first_exam');sys.path[:0]=[str(x/'runtime'),str(x/'benchmarks/witnessbench')]
from adapter import Adapter
from metric_rules import validate_metrics
for t in sorted((x/'tasks/witnessbench').glob('witnessbench-[mp]*-standard')):
 cfg=json.loads((t/'tests/instance.json').read_text())
 a=Adapter(cfg)
 assert a.fingerprint()==cfg['initial_state_sha256'],t.name
 actions=json.loads((t/'solution/actions.json').read_text())
 for n in range(10):
  end=actions.index('ACTION5')+1
  if n in [0,2,4,5,8]:
   a.step('SKIP')
  else:
   for cmd in actions[:end]:et=a.step(cmd)
  actions=actions[end:]
 assert a.metrics()['map_results']==[0,1,0,1,0,0,1,1,0,1],(t.name,a.metrics())
 assert et.terminated and not a.success()
 validate_metrics({'metrics':a.metrics(),'success':False,'sim_error':False},cfg)
 print(t.name,'half',a.metrics()['map_score'],flush=True)
 a.close()
