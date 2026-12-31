"""Native DouZero and UNO multi-hand rollout, privacy and paper score tests."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'game_first_exam/runtime'),str(ROOT/'scripts')]
from game_schemas import register_schemas
from encoding import state_hash
from grade import grade
from reducers import card_match, card_native_payoffs
from server import Game, InvalidAction

register_schemas()

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    spec.loader.exec_module(module)
    return module

load('single_hand',ROOT/'game_first_exam/benchmarks/llm4cardgame/adapter.py')
native=load('native_card_match',ROOT/'game_first_exam/benchmarks/llm4cardgame_match/adapter.py')
rules=load('native_card_match_rules',ROOT/'game_first_exam/benchmarks/llm4cardgame_match/metric_rules.py')
TASKS=sorted((ROOT/'game_first_exam/tasks/llm4cardgame-match').glob('*-standard'))


def config(task,hands=3):
    value=json.loads((task/'tests/instance.json').read_text())
    value['hands']=hands
    return value


class NativeMatches(unittest.TestCase):
    def test_complete_native_matches_and_private_reproduction(self):
        self.assertEqual(len(TASKS),7)
        for task in TASKS:
            value=config(task)
            with self.subTest(task=task.name),tempfile.TemporaryDirectory() as out:
                # Skip video encoding here; recorder is exercised by existing card tests.
                with patch.object(Game,'record_frame',lambda self:None):
                    game=Game.open(native.Adapter,value,None,out)
                    self.assertIsNone(game.final)
                    actual=game.initialization['seeds']
                    replay=native.Adapter({**value,**actual})
                    self.assertEqual(replay.fingerprint(),game.initial_hash)
                    for n in range(3000):
                        if game.final is not None:break
                        obs=game.observe()
                        self.assertEqual(replay.observe(),obs['observation'])
                        before=game.adapter.fingerprint()
                        game.adapter.frame();game.adapter.metrics();game.adapter.spec()
                        self.assertEqual(game.adapter.fingerprint(),before)
                        action=obs['observation']['game']['legal_actions'][0]
                        game.submit({'action':action,'expected_step':n,'request_id':str(n)})
                        replay.step(action)
                        self.assertEqual(replay.fingerprint(),game.adapter.fingerprint())
                    self.assertIsNotNone(game.final)
                    self.assertEqual(game.final['reason'],'native_terminated')
                    result=grade(game.final,value,rules.validate_metrics)
                    self.assertEqual(result['success'],1)
                    self.assertEqual(result['native_metrics']['hands_completed'],3)
                    self.assertFalse(card_match([result],True)['paper_protocol_complete'])
                    bad=copy.deepcopy(game.final)
                    bad['metrics']['hand_results'][0]['native_score']=99
                    with self.assertRaises(ValueError):grade(bad,value,rules.validate_metrics)
                    game.close();replay.close()

    def test_douzero_rollout_matches_the_unwrapped_native_engine(self):
        for role in ('landlord','farmer'):
            hand=native.DouHand(role,44,123)
            # Independent native engine replay using exact deal and executed actions.
            players={p:native.PendingPlayer() for p in native.ROLES}
            engine=native.GameEnv(players)
            deck=[r for r in range(3,15) for _ in range(4)]+[17]*4+[20,30]
            import numpy as np
            np.random.RandomState([44,0]).shuffle(deck)
            engine.card_play_init({'landlord':sorted(deck[:20]),'landlord_up':sorted(deck[20:37]),
                'landlord_down':sorted(deck[37:]),'three_landlord_cards':sorted(deck[17:20])})
            cursor=0
            while not hand.ended:
                hand.step(hand.observe()['legal_actions'][0])
                for action in hand.env.card_play_action_seq[cursor:]:
                    players[engine.acting_player_position].action=copy.deepcopy(action)
                    engine.step()
                    cursor+=1
            self.assertTrue(engine.game_over)
            self.assertEqual(engine.get_winner(),hand.env.get_winner())
            self.assertEqual(engine.player_utility_dict,hand.env.player_utility_dict)
            self.assertEqual(engine.played_cards,hand.env.played_cards)
            self.assertEqual(engine.bomb_num,hand.env.bomb_num)

    def test_doudizhu_hidden_allocations_do_not_change_public_observation(self):
        hand=native.DouHand('landlord',44,123)
        observation=hand.observe();before=hand.fingerprint()
        up=hand.env.info_sets['landlord_up'].player_hand_cards
        down=hand.env.info_sets['landlord_down'].player_hand_cards
        i,j=next((i,j) for i,a in enumerate(up) for j,b in enumerate(down) if a!=b)
        up[i],down[j]=down[j],up[i]
        up.sort();down.sort()
        hand.env.game_infoset=hand.env.get_infoset()
        self.assertNotEqual(hand.fingerprint(),before)
        now=hand.observe()
        self.assertEqual(observation,now)
        self.assertNotIn('all_handcards',json.dumps(now))

    def test_invalid_native_action_does_not_close_match(self):
        value=config(next(t for t in TASKS if 'doudizhu-landlord' in t.name),1)
        with tempfile.TemporaryDirectory() as out,patch.object(Game,'record_frame',lambda self:None):
            game=Game.open(native.Adapter,value,None,out)
            before=game.adapter.fingerprint()
            with self.assertRaises(InvalidAction):
                game.submit({'action':'[]','expected_step':0,'request_id':'illegal-lead'})
            self.assertIsNone(game.final)
            self.assertEqual(game.steps,0)
            self.assertEqual(before,game.adapter.fingerprint())
            game.close()
            result=grade(game.final,value,rules.validate_metrics)
            self.assertEqual(result['success'],0)
            self.assertEqual(result['native_metrics']['hands_completed'],0)

    def test_paper_role_balance_and_uno_reward_are_separate(self):
        rows=[]
        for game,role,score in [('doudizhu','landlord',.4),('doudizhu','farmer',.8),('uno','0',-.2)]:
            rows.append({'native_metrics':{'game':game,'role':role,'native_score':score,
                'match_complete':True,'hands_required':500}})
        result=card_match(rows,True)
        self.assertAlmostEqual(result['paper_scores']['doudizhu_balanced_win_rate'],.6)
        self.assertEqual(result['paper_scores']['uno_mean_native_reward'],-.2)
        self.assertTrue(result['paper_protocol_complete'])
        rows[-1]['native_metrics']['match_complete']=False
        self.assertIsNone(card_match(rows,True)['paper_scores']['uno_mean_native_reward'])

    def test_public_uno_trace_can_be_replayed_without_private_seed(self):
        from uno_agent_demo import load as load_replay
        value=config(next(t for t in TASKS if '-uno-' in t.name),1)
        with tempfile.TemporaryDirectory() as out,patch.object(Game,'record_frame',lambda self:None):
            path=Path(out)
            game=Game.open(native.Adapter,value,None,path)
            while game.final is None:
                game.submit({'action':game.observe()['observation']['game']['legal_actions'][0],
                             'expected_step':game.steps,'request_id':str(game.steps)})
            game.close()
            events=[json.loads(line) for line in (path/'episode.jsonl').read_text().splitlines()]
            # Playback needs only public observations/actions, never initialization evidence.
            public=path/'public.jsonl'
            public.write_text('\n'.join(json.dumps(e) for e in events
                if e['event'] in {'observation','step'}))
            profile=path/'config.json'
            profile.write_text(json.dumps({'agents':[{'name':'codex','model_name':'fixture-only'}]}))
            model,frames,actions=load_replay(public,profile)
            self.assertEqual(model,'fixture-only')
            self.assertEqual(len(frames),game.steps+1)
            self.assertEqual(len(actions),game.steps)
            self.assertEqual(frames[-1][1]['hands_completed'],1)
            from card_match_timings import collect
            timings, summary=collect(path/'episode.jsonl')
            self.assertEqual(len(timings),1)
            self.assertEqual(summary['completed_hands'],1)
            self.assertEqual(timings[0]['client_decisions'],game.steps)
            self.assertGreaterEqual(timings[0]['wall_seconds'],timings[0]['adapter_step_seconds'])
            self.assertAlmostEqual(summary['sum_wall_seconds'],timings[-1]['end_elapsed_seconds'])
            self.assertAlmostEqual(summary['active_hand_elapsed_seconds'],0)

    def test_opponent_only_poker_outcome_is_scored_without_redeal(self):
        value=config(next(t for t in TASKS if '-leduc-holdem-' in t.name),1)
        # A real initial opponent fold, located deterministically in native deals.
        for seed in range(200):
            hand=native.RLCardAdapter({**value,'seed':seed,'opponent_seed':3,
                'controlled_player':0},allow_initial_terminal=True)
            if hand.ended:
                break
        else:
            self.fail('Fixture search found no native opponent-only outcome')
        payoff=hand.total_return
        match=native.Adapter(value)
        match.child.close();match.child=hand
        before=match.fingerprint()
        self.assertEqual(match.observe()['game']['legal_actions'],['continue'])
        match.validate_action('continue')
        self.assertEqual(before,match.fingerprint())
        transition=match.step('continue')
        self.assertTrue(transition.terminated)
        self.assertEqual(transition.reward,payoff)
        self.assertEqual(match.metrics()['hands_completed'],1)
        self.assertEqual(match.metrics()['native_return'],payoff)
        self.assertEqual(match.metrics()['hand_results'][0]['native_steps'],hand.env.timestep)
        match.close()

    def test_new_payoff_scales_and_short_matches_are_not_averaged(self):
        rows=[{'native_metrics':{'game':name,'role':'0','native_score':score,
            'match_complete':True,'hands_required':hands}}
            for name,hands,score in [('leduc-holdem',1000,2.1),
                ('limit-holdem',1000,3.2),('no-limit-holdem',1000,11.0),
                ('gin-rummy',100,-.34)]]
        result=card_native_payoffs(rows,True)
        self.assertEqual(result['native_mean_payoffs']['gin-rummy'],-.34)
        self.assertFalse(result['protocol_complete'])
        rows[0]['native_metrics']['hands_required']=3
        self.assertIsNone(card_native_payoffs(rows,True)['native_mean_payoffs']['leduc-holdem'])
        self.assertFalse(card_native_payoffs.aggregate_primary)

    def test_renderer_displays_native_leduc_scalar_hand(self):
        # A visible card change must alter the view even though the native
        # representation is a string rather than the other games' hand lists.
        observation={'hand_index':1,'hands_completed':0,'total_hands':3,
            'last_result':None,'game':{'player_id':0,'state':{'hand':'SK'}}}
        first=native._renderer.render('leduc-holdem',observation)
        observation['game']['state']['hand']='SQ'
        second=native._renderer.render('leduc-holdem',observation)
        self.assertEqual(first.shape,(1080,1920,3))
        self.assertFalse((first==second).all())


if __name__=='__main__':
    unittest.main()
