"""Native submission configuration/evidence regressions without compilers or games."""
import copy
import importlib.util
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import Mock,patch

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'game_first_exam/runtime'),str(ROOT/'game_first_exam/runtime/submissions')]
import config_schema
from submission_config import PROTOCOL, validate_instance


class SubmissionTests(unittest.TestCase):
    def setUp(self):
        schema = types.SimpleNamespace(
            BENCHMARK='fixture', SCHEMA_VERSION='1.0.0', PROTOCOL=PROTOCOL, FIELDS=set(),
            PROFILES={'public'}, METRICS={'native_score', 'rank_score'},
            REDUCERS={('family_macro', '1.0.0')}, validate=lambda instance: None,
        )
        self.enterContext(patch.dict(config_schema._SCHEMAS))
        config_schema.register_instance_schema(schema)
        self.instance = dict(
            benchmark='fixture', env_id='example', family='fixture', seed=0,
            protocol=PROTOCOL, schema_version='game-submission-instance/1.0',
            engine_commit='a' * 40, submission_files=['design.json'], observation_profile='public',
            metric_spec=dict(primary='native_score', reducer='family_macro',
                             reducer_version='1.0.0', success_label='goal'),
        )
        validate_instance(self.instance)

    def test_layout_rejects_mismatched_native_sources_and_collection_order(self):
        from benchmark_tools.collected_files import validate_layout
        from game_exams import Exam

        task = Path(self.enterContext(tempfile.TemporaryDirectory())) / "fixture-standard"
        compose = task / "environment/docker-compose.yaml"
        compose.parent.mkdir(parents=True)
        compose.write_text("services:\n  main:\n    image: fixture\n")
        config = {"metadata": {"protocol": PROTOCOL},
                  "verifier": {"collect": [{"service": "rcb_monitor"}, {"service": "main"}]}}
        exam = Exam(task, config, self.instance)
        schema = config_schema.instance_schema("fixture")
        schema.NATIVE_BINDINGS = {"/workspace/engine": "fixture/engine"}
        schema_file = ROOT / "fixture/instance_schema.py"
        runtime = ROOT / "game_first_exam/runtime"
        verifier = {"/tests/" + name: runtime / "submissions" / name
                    for name in ("submission_config.py", "submission_grade.py", "sandbox.py")}
        verifier.update({"/tests/instance_schema.py": schema_file,
                         "/tests/adapter.py": schema_file.with_name("adapter.py"),
                         "/tests/config_schema.py": runtime / "config_schema.py",
                         "/tests/reducers.py": runtime / "reducers.py",
                         "/workspace/engine": ROOT / "fixture/engine"})
        environment = {"/app/game/engine": ROOT / "fixture/engine"}

        def copied(path, *, index):
            return (environment if path.parent.name == "environment" else verifier), []

        def check():
            return validate_layout(exam, schema, images={}, schema_file=schema_file)

        with patch("files_image.copied_from", side_effect=copied):
            self.assertEqual(check(), task / "environment/instance.json")
            for bindings, key in ((environment, "/app/game/engine"), (verifier, "/workspace/engine"),
                                  (verifier, "/tests/adapter.py")):
                with self.subTest(key=key), patch.dict(bindings, {key: ROOT / "stale"}):
                    with self.assertRaisesRegex(ValueError, "binding"):
                        check()
            with compose.open("a") as stream:
                stream.write("  sim:\n    image: practice\n")
            with self.assertRaisesRegex(ValueError, "collection"):
                check()
            config["verifier"]["collect"].append({"service": "sim"})
            self.assertEqual(check(), task / "environment/instance.json")
            config["verifier"]["collect"].reverse()
            with self.assertRaisesRegex(ValueError, "collection"):
                check()

    def test_unknown_submission_conditions_fail_before_execution(self):
        instance = self.instance
        for change in ({'protocol':'game-standard/2.2'},{'engine_commit':'main'},{'match_seeds':[1]},
                       {'players':True},{'seat_rotation':'none'},{'submission_files':['../bot.cpp']},
                       {'observation_profile':'extra-private-state'},{'native_timeout':999}):
            with self.subTest(change=change),self.assertRaises((ValueError,TypeError)):
                validate_instance({**instance,**change})

    def test_independent_grade_ignores_claimed_scores_and_separates_faults(self):
        instance = self.instance
        spec=importlib.util.spec_from_file_location('submission_test_grade',ROOT/'game_first_exam/runtime/submissions/submission_grade.py')
        grade=importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules,{'adapter':types.SimpleNamespace(evaluate=Mock())}):spec.loader.exec_module(grade)
        for case in ('forged','missing','fault','declared-primary'):
            with self.subTest(case=case),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);source=root/'input';source.mkdir()
                (source/'reward.json').write_text('{"primary_score":99999,"success":1}')
                if case!='missing':(source/'design.json').write_text('{}')
                active=copy.deepcopy(instance)
                if case=='declared-primary':
                    active['metric_spec']['primary'] = 'rank_score'
                    active['submission_files'] = ['bot.cpp']
                    (source/'bot.cpp').write_text('int main(){}')
                evaluator=Mock(return_value={'native_score':42,'rank_score':0.5,'success':True,'steps':1})
                if case=='fault':evaluator.side_effect=OSError('native engine unavailable')
                with patch.object(grade,'Sandbox'),patch.object(grade,'evaluate',evaluator):
                    rewards=grade.grade(active,source,root/'verifier')
                self.assertEqual(rewards['infra_error'],int(case=='fault'))
                self.assertEqual(rewards.get('primary_score'),{'forged':42,'missing':0,'fault':None,'declared-primary':0.5}[case])
                if case=='missing':evaluator.assert_not_called()
                final=json.loads((root/'verifier/final.json').read_text())
                self.assertEqual(final['result_valid'],case!='fault')

    def test_native_submission_metrics_use_the_existing_harbor_summary(self):
        from game_reports import summarize_trial
        with tempfile.TemporaryDirectory() as tmp:
            trial=Path(tmp);(trial/'verifier').mkdir()
            (trial/'verifier/final.json').write_text(json.dumps({'reason':'submission_evaluated','metrics':{'native_score':1.25},'error_category':None}))
            (trial/'verifier/metrics.json').write_text(json.dumps({'native_metrics':{'native_score':1.25}}))
            result=trial/'result.json'
            result.write_text(json.dumps({'task_name':'example','verifier_result':{'rewards':{'success':1,'primary_score':1.25,'graded_by_submission':1,'steps':10,'infra_error':0}}}))
            row=summarize_trial(result)
            self.assertTrue(row['valid']);self.assertEqual(row['native_metrics']['native_score'],1.25)

    def test_negative_native_utility_floor_applies_to_missing_and_illegal_submissions(self):
        from config_schema import instance_schema
        from sandbox import SubmissionError
        instance = self.instance
        schema=instance_schema(instance['benchmark'])
        spec=importlib.util.spec_from_file_location('negative_score_grade',ROOT/'game_first_exam/runtime/submissions/submission_grade.py')
        grade=importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules,{'adapter':types.SimpleNamespace(evaluate=Mock())}):spec.loader.exec_module(grade)
        with patch.object(schema,'INVALID_SUBMISSION_SCORE',-1,create=True):
            for missing in (True,False):
                with self.subTest(missing=missing),tempfile.TemporaryDirectory() as tmp:
                    root=Path(tmp);source=root/'input';source.mkdir()
                    if not missing:(source/'design.json').write_text('{}')
                    evaluator=Mock(side_effect=SubmissionError('illegal native choice'))
                    with patch.object(grade,'Sandbox'),patch.object(grade,'evaluate',evaluator):
                        rewards=grade.grade(instance,source,root/'verifier')
                    self.assertEqual(rewards['primary_score'],-1)
                    self.assertEqual(rewards['return'],-1)
                    self.assertEqual(rewards['success'],0)
                    self.assertTrue(rewards['result_valid']);self.assertEqual(rewards['infra_error'],0)
                    final=json.loads((root/'verifier/final.json').read_text())
                    self.assertFalse(final['metrics']['submission_valid'])
                    if missing:evaluator.assert_not_called()

    def test_failure_score_is_trusted_finite_configuration(self):
        from config_schema import instance_schema
        from submission_config import validate_instance as validate_submission
        instance = self.instance
        schema=instance_schema(instance['benchmark'])
        for score in (True,float('nan'),float('inf'),'minus one'):
            with self.subTest(score=score),patch.object(schema,'INVALID_SUBMISSION_SCORE',score,create=True),self.assertRaisesRegex(ValueError,'failure score'):
                validate_submission(instance)
        with self.assertRaises(ValueError):validate_submission({**instance,'INVALID_SUBMISSION_SCORE':999})

    def test_unrated_native_submission_is_not_zero_or_infrastructure(self):
        from game_reports import summarize_trial
        with tempfile.TemporaryDirectory() as tmp:
            trial=Path(tmp);(trial/'verifier').mkdir()
            (trial/'verifier/final.json').write_text(json.dumps({
                'reason':'submission_rejected','error_category':'submission','metrics':{'native_rating':None}}))
            result=trial/'result.json'
            result.write_text(json.dumps({'task_name':'example','verifier_result':{'rewards':{
                'success':0,'result_valid':0.0,'submission_error':1,'graded_by_submission':1.0,'infra_error':0}}}))
            row=summarize_trial(result)
            self.assertFalse(row['valid'])
            self.assertEqual(row['error_category'],'submission')
            self.assertIsNone(row['native_metrics']['native_rating'])


if __name__=='__main__':unittest.main()
