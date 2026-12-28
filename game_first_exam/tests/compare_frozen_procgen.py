"""Compare every frozen visual task against a separate native Gym3 environment."""
import sys,json,importlib.util
from pathlib import Path
import numpy as np
from procgen import ProcgenGym3Env
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'game_first_exam/runtime')]
for group in ['coinrun','procgen']:
 sys.path.insert(0,str(root/'game_first_exam/benchmarks'/group))
 for name in ['adapter','instance_schema']:sys.modules.pop(name,None)
 import adapter
 for task in sorted((root/'game_first_exam/tasks'/group).glob('*standard')):
  cfg=json.loads((task/'tests/instance.json').read_bytes())
  env=ProcgenGym3Env(num=1,env_name=cfg.get('game','coinrun'),num_levels=1,start_level=cfg['seed'],rand_seed=cfg['seed'],num_threads=1,distribution_mode=cfg['distribution_mode'],use_sequential_levels=False,paint_vel_info=False)
  a=adapter.Adapter(cfg)
  try:
   assert a.fingerprint()==cfg['initial_state_sha256']
   _,o,_=env.observe()
   assert np.array_equal(a.frame(),o['rgb'][0])
   for index in list(range(15))*3:
    x=a.step(adapter.ACTIONS[index])
    env.act(np.array([index],np.int32))
    reward,o,end=env.observe()
    assert x.reward==float(reward[0]) and x.terminated==bool(end[0])
    assert a.env.get_state()==env.get_state()
    if end[0]:break
    assert np.array_equal(a.frame(),o['rgb'][0])
   print(task.name,'MATCH',flush=True)
  finally:a.close();env.close()
 sys.path.pop(0)
