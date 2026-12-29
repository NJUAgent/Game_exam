"""Check each frozen reference and its native continuation against an independent engine."""
import importlib.util,json,sys,unittest
from pathlib import Path
import numpy as np
g=sys.argv[1]
root=Path(__file__).resolve().parents[2]
p=root/'game_first_exam/tests'/f'test_{g}_native.py'
spec=importlib.util.spec_from_file_location('native_compare',p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
case=m.TetrisNativeTests() if g=='tetris' else m.Game2048NativeTests()
for task in sorted((root/'game_first_exam/tasks'/g).glob('*standard')):
 cfg=json.loads((task/'tests/instance.json').read_bytes())
 actions=json.loads((task/'solution/actions.json').read_bytes())
 a=m.backend.Adapter(cfg);raw=m.native_env(cfg)
 try:
  obs,_=raw.reset(seed=cfg['seed'])
  assert a.fingerprint()==cfg['initial_state_sha256']
  np.testing.assert_array_equal(a.frame(),obs if g=='tetris' else raw.render())
  case.assert_state_equal(m.native_state(a.env),m.native_state(raw))
  all_actions=list(actions)
  all_actions+=['HARD_DROP']*100 if g=='tetris' else list(m.backend.ACTIONS)*2500
  ended=False
  for i,action in enumerate(all_actions,1):
   obs,reward,term,trunc,_=raw.step(m.backend.ACTIONS[action])
   t=a.step(action)
   assert (t.reward,t.terminated,t.truncated)==(float(reward),bool(term),bool(trunc))
   case.assert_state_equal(m.native_state(a.env),m.native_state(raw))
   np.testing.assert_array_equal(a.frame(),obs if g=='tetris' else raw.render())
   if i==len(actions):
    assert a.success(),task.name
    if g=='tetris':
     import copy
     sys.path.insert(0,str(root/'game_first_exam/benchmarks/tetris'))
     from metric_rules import validate_metrics
     final=dict(metrics=a.metrics(),success=True,steps=i,terminated=t.terminated,truncated=t.truncated,sim_error=0)
     final['return']=a.metrics()['native_return']
     validate_metrics(final,cfg)
     forged=copy.deepcopy(final)
     forged['metrics']['lines_cleared']+=1
     try:validate_metrics(forged,cfg)
     except ValueError:pass
     else:raise AssertionError('Inflated line count accepted')
     print(task.name,'inflated lines rejected',flush=True)
   if term or trunc:ended=True;break
  assert ended,task.name
  print(task.name,'reference',len(actions),'native end',i,a.metrics(),flush=True)
 finally:a.close();raw.close()


# Check valid failing policies and reject a forged success flag on each frozen seed.
sys.path.insert(0, str(root/'game_first_exam/benchmarks'/g))
from metric_rules import validate_metrics
for task in sorted((root/'game_first_exam/tasks'/g).glob('*standard')):
 cfg=json.loads((task/'tests/instance.json').read_bytes())
 a=m.backend.Adapter(cfg)
 try:
  total=0
  for i in range(1,101 if g=='tetris' else 17):
   t=a.step('HARD_DROP' if g=='tetris' else 'UP')
   total+=t.reward
   if t.terminated or t.truncated:break
  assert not a.success(),task.name
  final=dict(metrics=a.metrics(),success=False,steps=i,terminated=t.terminated,truncated=t.truncated,sim_error=0)
  final['return']=total
  validate_metrics(final,cfg)
  try:validate_metrics(dict(final,success=True),cfg)
  except ValueError:pass
  else:raise AssertionError('Forged success accepted')
  print(task.name,'valid failure',i,a.metrics(),flush=True)
 finally:a.close()
