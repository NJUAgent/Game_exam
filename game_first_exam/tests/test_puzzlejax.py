"""Actual PuzzleJAX engine paired regression; requires pinned native CPU packages."""
from pathlib import Path
import copy,hashlib,importlib.util,json,sys,unittest
import numpy as np
import jax
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'game_first_exam/runtime'))
sp=importlib.util.spec_from_file_location('test_native_pj',ROOT/'game_first_exam/benchmarks/puzzlejax/adapter.py')
module=importlib.util.module_from_spec(sp);sp.loader.exec_module(module)

def digest(state):
 return hashlib.sha256(json.dumps({k:np.asarray(getattr(state,k)).tolist()for k in state.__dataclass_fields__},sort_keys=True).encode()).hexdigest()

class NativePuzzleJAX(unittest.TestCase):
 def make(self,game='sokoban_basic'):
  i=json.loads((ROOT/'game_first_exam/tests/benchmarks/puzzlejax/instance.json').read_text());i.update(game=game,env_id=game,family=game)
  return module.Adapter(i)
 def test_three_native_engines_and_readonly(self):
  from lark import Lark
  for game in ['sokoban_basic','notsnake','sokoban_match3']:
   with self.subTest(game=game):
    a=self.make(game)
    from puzzlescript_jax.preprocessing import get_tree_from_txt,LARK_SYNTAX_PATH
    from puzzlescript_jax.env import PJParams
    from env_wrappers import RepresentationWrapper
    tree,error,_=get_tree_from_txt(Lark(Path(LARK_SYNTAX_PATH).read_text(),start='ps_game',maybe_placeholders=False),game,test_env_init=False)
    self.assertEqual(int(error),0)
    native=RepresentationWrapper(tree,level_i=0,debug=False,print_score=False);params=PJParams(level=native.get_level(0));rng=jax.random.PRNGKey(0);_,state=native.reset(rng=rng,params=params)
    self.assertEqual(digest(a.state),digest(state))
    for action in ['left','up','right','down','action']*2:
     rng,_=jax.random.split(rng);_,state,reward,done,_=native.step_env(rng=rng,state=state,action=module.ACTIONS[action],params=params)
     t=a.step(action);self.assertEqual(digest(a.state),digest(state));self.assertEqual(t.reward,float(reward));self.assertEqual(t.terminated,bool(done));self.assertTrue(np.array_equal(a.rng,rng))
     before=a.fingerprint();a.observe();a.metrics();a.spec();frame=a.frame();self.assertEqual(before,a.fingerprint());self.assertEqual(frame.dtype,np.uint8)
     if done:break
 def test_invalid_action_does_not_advance_prng(self):
  a=self.make();before=a.fingerprint()
  with self.assertRaises(ValueError):a.step('reset')
  self.assertEqual(a.fingerprint(),before)
 def test_native_sokoban_win(self):
  a=self.make();path=ROOT/'game_first_exam/tasks/puzzlejax/puzzlejax-sokoban-basic-l00-i01-standard/solution/actions.json'
  for action in json.loads(path.read_text()):a.step(action)
  self.assertTrue(a.success());self.assertEqual(a.metrics()['native_steps'],33)

if __name__=='__main__':unittest.main()
