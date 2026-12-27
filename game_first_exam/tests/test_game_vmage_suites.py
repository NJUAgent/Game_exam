"""The upstream default selection stays distinct from its extra native level."""
from pathlib import Path
import sys,unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts'))
from prepare_games import load_suite
from vmage_practice import evaluation_plan, score_summary, task_name

class VMageSuiteSelection(unittest.TestCase):
    def test_default_extra_and_smoke_coverage(self):
        default,dp=load_suite('vmage');extra,ep=load_suite('vmage-extra');smoke,sp=load_suite('vmage-smoke')
        self.assertEqual(len(dp),33);self.assertEqual(len(ep),1);self.assertEqual(len(sp),5)
        self.assertEqual(set(ep),{'vmage-tempestrun-l05-i01-standard'})
        self.assertFalse(set(dp)&set(ep));self.assertTrue(set(sp)<=set(dp))
        self.assertIn('vmage-supermario-l00-i01-standard',dp)
        self.assertEqual(len(set(dp)|set(ep)),34)

    def test_default_order_and_tasks_match_frozen_native_inventory(self):
        suite,plans=load_suite('vmage')
        names=[r['name'] for r in suite['tasks']]
        expected=[]
        for game,levels in [('flappybird',range(1,8)),('supermario',[1,2,3,4,5,6,7,8,9,0]),('pong',range(1,4)),('race',range(1,10)),('tempestrun',range(1,5))]:
            expected.extend(f'vmage-{game}-l{level:02}-i01-standard' for level in levels)
        self.assertEqual(names,expected)
        self.assertEqual(len(names),len(set(names)))
        self.assertFalse(any('no-history' in n or 'no_history' in n for n in names))
        self.assertEqual({r['benchmark'] for r in suite['tasks']},{'vmage'})

    def test_ranked_modes_have_frozen_levels_and_anchors(self):
        plan, suite, _ = evaluation_plan()
        self.assertEqual(len(suite["tasks"]), 19)
        self.assertEqual(sum(len(g["formal"]) for g in plan["games"].values()), 8)
        self.assertEqual(plan["reference_trials"], 10)
        self.assertEqual(plan["games"]["race"]["reference_wins"]["l08"], 0)
        self.assertEqual(plan["games"]["race"]["reference_wins"]["l09"], 0)

    def test_ranked_score_uses_anchors_and_binary_race_result(self):
        plan, _, _ = evaluation_plan()
        rows = {"standard": [], "formal": []}
        for game, g in plan["games"].items():
            for phase in rows:
                rows[phase].extend(
                    {"task": task_name(game, level),
                     "raw_score": (100 if level == "l08" else 0) if game == "race" else g["anchors"][level]}
                    for level in g[phase]
                )
        score = score_summary(plan, rows["standard"], rows["formal"])
        self.assertAlmostEqual(score["standard"]["games"]["race"], 0.30)
        self.assertAlmostEqual(score["practice_to_test"]["games"]["race"], 30/65)
        self.assertAlmostEqual(score["standard"]["games"]["pong"], 0.30)
        self.assertAlmostEqual(score["overall"], 0.7*score["standard"]["score"] + 0.3*score["practice_to_test"]["score"])
        self.assertAlmostEqual(score["matched_delta"], 0)
        with self.assertRaises(ValueError):
            score_summary(plan, rows["standard"][:-1], [])


    def test_report_separates_native_units_and_binds_coding(self):
        from game_conditions import group_keys, report_record
        from game_instructions import declared_for
        _, _, frozen = evaluation_plan()
        groups = {}
        for name, exam in frozen.items():
            self.assertTrue(declared_for(exam.config, "coding"))
            self.assertEqual(exam.agent_instructions["by_type"], {"coding": "instruction.md"})
            self.assertEqual(exam.interface["timing"], "action-stepped")
            self.assertEqual(exam.interface["action_mode"], "enum")
            self.assertTrue(exam.interface["images"])
            groups[name] = report_record(exam.instance, exam.mode, None)
        self.assertEqual(len(set(dict(group_keys(groups)).values())), 5)

    def test_ranked_scores_saturate_and_exclude_unmatched_results(self):
        plan, suite, _ = evaluation_plan()
        rows = [{"task": row["name"], "raw_score": 100 if row["family"].startswith("race-") else 10000}
                for row in suite["tasks"]]
        report = score_summary(plan, rows, [])
        self.assertEqual(report["standard"]["score"], 1)
        self.assertNotIn("overall", report)
        with self.assertRaises(ValueError):
            score_summary(plan, [], rows)

    def test_ranked_scores_reject_duplicates_and_invalid_values(self):
        plan, suite, _ = evaluation_plan()
        rows = [{"task": row["name"], "raw_score": 0} for row in suite["tasks"]]
        self.assertEqual(score_summary(plan, rows, [])["standard"]["score"], 0)
        with self.assertRaises(ValueError):
            score_summary(plan, rows + rows[:1], [])
        for score in (float("nan"), float("inf"), -1, True):
            with self.subTest(score=score), self.assertRaises(ValueError):
                score_summary(plan, [*rows[:-1], dict(rows[-1], raw_score=score)], [])


if __name__ == "__main__":
    unittest.main()
