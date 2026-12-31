"""Pinned native JAX engine and the official ASCII observation wrapper."""
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
from contracts import Capabilities,Transition
COMMIT='7b46a9a6f5ce82b8e9b66f3bc722d247b37ce93e'
ACTIONS={'left':0,'down':1,'right':2,'up':3,'action':4}
class Adapter:
 def __init__(self,instance,assets=None):
  if instance['engine_commit']!=COMMIT:raise ValueError('PuzzleJAX source mismatch')
  if os.environ.get('PYTHONHASHSEED')!='0':raise RuntimeError('PYTHONHASHSEED=0 is required before interpreter startup')
  root=Path(__file__).resolve().parent/'vendor'
  manifest=json.loads((root/'SOURCE.json').read_text())
  for name,checksum in manifest['files'].items():
   if hashlib.sha256((root/name).read_bytes()).hexdigest()!=checksum:raise RuntimeError('PuzzleJAX source digest mismatch: '+name)
  import importlib.metadata
  for name,version in instance['engine_versions'].items():
   if importlib.metadata.version(name)!=version:raise RuntimeError('PuzzleJAX dependency mismatch: '+name)
  sys.path.insert(0,str(root))
  import jax
  from lark import Lark
  from puzzlescript_jax.globals import LARK_SYNTAX_PATH,TREES_DIR
  from puzzlescript_jax.preprocessing import get_tree_from_txt
  from puzzlescript_jax.env import PJParams
  from env_wrappers import RepresentationWrapper
  from public_rules import extract_section
  self.jax=jax;self.instance=instance
  Path(TREES_DIR).mkdir(parents=True,exist_ok=True)
  parser=Lark(Path(LARK_SYNTAX_PATH).read_text(encoding='utf-8'),start='ps_game',maybe_placeholders=False)
  tree,error,message=get_tree_from_txt(parser,instance['game'],test_env_init=False)
  if int(error)!=0:raise RuntimeError('native PuzzleScript parse failed: '+str(error))
  self.env=RepresentationWrapper(tree,level_i=instance['level_index'],debug=False,print_score=False)
  self.params=PJParams(level=self.env.get_level(instance['level_index']))
  self.rng=jax.random.PRNGKey(instance['seed']);_,self.state=self.env.reset(rng=self.rng,params=self.params)
  game=root/'custom_games'/(instance['game']+'.txt')
  if not game.exists():game=root/'data/scraped_games'/(instance['game']+'.txt')
  self.rules='\n'.join(extract_section(str(game),'RULES'))
  self.total_return=0.;self.ended=False;self.cached=self.env.render_ascii_and_legend(self.state)
  if instance['game'] == 'atlas shrank':
   # Compile the native transition before play using immutable inputs. Discard the
   # returned state and RNG so the first visible transition still uses the frozen seed.
   step_rng, _ = self.jax.random.split(self.rng)
   result = self.env.step_env(rng=step_rng, state=self.state, action=ACTIONS['left'], params=self.params)
   self.jax.block_until_ready(result)
 def spec(self):
  return {'adapter_version':'1.0.0','capabilities':Capabilities(images=False,action_mode='enum').to_dict(),
   'action_schema':{'type':'string','enum':list(ACTIONS)},
   'observation':'Official visible ASCII state with legend and the public RULES section.',
   'actions':'Native left/down/right/up/action. No manual restart, undo or level navigation.',
   'goal':'Satisfy the selected level native win condition within the public action budget.'}
 def observe(self):return {'ascii':self.cached,'rules':self.rules}
 def validate_action(self,action):
  if not isinstance(action,str) or action not in ACTIONS:raise ValueError("unsupported native PuzzleJAX action")
 def step(self,action):
  self.validate_action(action)
  if self.ended:raise ValueError('episode closed')
  self.rng,_=self.jax.random.split(self.rng)
  _,self.state,reward,done,info=self.env.step_env(rng=self.rng,state=self.state,action=ACTIONS[action],params=self.params)
  self.ended=bool(done);self.total_return+=float(reward)
  if self.ended!=bool(self.state.win):raise RuntimeError('unexplained native terminal flag')
  self.cached=self.env.render_ascii_and_legend(self.state)
  return Transition(float(reward),terminated=bool(self.state.win))
 def success(self):return bool(self.state.win)
 def metrics(self):
  return {'success':int(self.success()),'native_return':self.total_return,'native_steps':int(self.state.step_i),
   'native_score':int(self.state.score),'native_restart':bool(self.state.restart)}
 def fingerprint(self):
  def serial(value):
   if hasattr(value,'tolist'):return value.tolist()
   raise TypeError(type(value).__name__)
  fields={k:getattr(self.state,k) for k in self.state.__dataclass_fields__}
  raw=json.dumps({'state':fields,'rng':self.rng,'ascii':self.cached},default=serial,sort_keys=True,separators=(',',':'),allow_nan=False)
  return hashlib.sha256(raw.encode()).hexdigest()
 def frame(self):
  import numpy as np
  frame=np.asarray(self.env.render(self.state,cv2=False),dtype=np.uint8)[...,:3]
  return np.repeat(np.repeat(frame,2,axis=0),2,axis=1)
 def close(self):pass
