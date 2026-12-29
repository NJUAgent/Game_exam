"""Scoring and completeness checks for mixed-game runs."""
import io
import sys
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
import run_games
from run_games import aggregate
from game_reports import summarize_trial


def record(benchmark, family, primary, reducer='family_macro'):
    return {'benchmark': benchmark, 'family': family, 'seed': 42, 'digest': 'frozen',
            'metric_spec': {'primary': primary, 'reducer': reducer, 'reducer_version': '1.0.0', 'success_label': 'test'}}


def trial(name, score, success=0, valid=True):
    return {'task': name, 'success': success, 'valid': valid, 'steps': 3,
            'native_metrics': {'score': score, 'achievement_fraction': score,
                               'achievements': {'wood': 1, 'diamond': 0}}}


class CompatibilityStatus(unittest.TestCase):
    def scored(self, score=0):
        row = trial('task', score)
        frozen = record('native', 'round', 'score')
        frozen['metric_spec']['success_label'] = 'not_applicable'
        aggregate([row], {'task': frozen})
        return row

    def test_score_only_keeps_native_scores_and_checks_binary_siblings(self):
        for agent, expected in (('oracle', 1), ('nop', 0), ('tamper', 0)):
            for score in (-5, 0, .75):
                row = self.scored(score)
                with self.subTest(agent=agent, score=score), redirect_stderr(io.StringIO()) as err:
                    self.assertEqual(run_games._reference_status(agent, [row]), 0)
                    self.assertIn('Binary assertion not applicable', err.getvalue())
                    if agent == 'tamper':
                        self.assertIn('No tamper protection verified', err.getvalue())
                    self.assertEqual((row['primary_score'], row['success']), (score, None))
                    # Legacy binary rows lack an explicit availability flag.
                    self.assertEqual(run_games._reference_status(agent, [row, {'success': expected}]), 0)
                    self.assertEqual(run_games._reference_status(agent, [row, {'success': 1 - expected}]), 2)

    def test_missing_or_contradictory_results_cannot_skip_assertions(self):
        row = self.scored()
        for rows in (None, [], [{}], [{'success': None}], [dict(row, valid=False)],
                     [dict(row, success=1)], [dict(row, success_available=0)],
                     [dict(row, primary_score=None)], [dict(row, primary_score=float('nan'))],
                     [dict(row, primary_score=True)], [{k: v for k, v in row.items() if k != 'success'}]):
            with self.subTest(rows=rows):
                self.assertEqual(run_games._reference_status('oracle', rows), 1)

    def test_compatibility_cli_checks_report_before_score_only_result(self):
        summary = dict(report_status='complete', evidence_complete=True, score_complete=True, trials=[self.scored()])
        with tempfile.TemporaryDirectory() as tmp:
            argv = ['run_games.py', '--suite', 'minihack', '--family', 'room', '--agent', 'oracle',
                    '--jobs-dir', tmp, '--name', 'example']
            def launch(*args, **kwargs):
                report = Path(tmp) / argv[-1] / 'game-report/summary.json'
                report.parent.mkdir(parents=True)
                report.write_text(json.dumps(summary))
                return run_games.subprocess.CompletedProcess(args, 0)
            with (patch.object(sys, 'argv', argv), patch('run_games.subprocess.run', side_effect=launch),
                  redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO())):
                self.assertEqual(run_games.main(), 0)
                argv[-1] = 'incomplete'
                summary['evidence_complete'] = False
                self.assertEqual(run_games.main(), 1)


class Reports(unittest.TestCase):
    @patch("game_conditions.reporting_rules", return_value={
        "minigrid": {"group_by": ["native_action_type"]},
        "crafter": {"group_by": ["full_actions"]},
        "textworld": {"group_by": ["split"], "macro_by": "task_name"},
    })
    def test_plan_groups_use_every_declared_condition_even_when_missing(self, _rules):
        from game_reports import report_record
        def groups(name, *cases):
            records = {}
            for i, fields in enumerate(cases):
                instance = dict(record(name, "level", "score"), observation_profile="rgb", **fields)
                records[str(i)] = report_record(instance, "standard", str(i))
            return aggregate([], records)["benchmarks"]
        for name, cases in (
            ("minigrid", [{"native_action_type": x} for x in ("CONTINUOUS", "MULTI_DISCRETE", "DISCRETE")]),
            ("crafter", [{"full_actions": x} for x in (True, False)]),
            ("textworld", [{"split": x, "task_name": "boil"} for x in ("train", "dev", "test")]),
        ):
            with self.subTest(name=name):
                result = groups(name, *cases)
                self.assertEqual(len(result), len(cases))
                self.assertTrue(all(g["missing"] == 1 for g in result.values()))
        with self.assertRaisesRegex(ValueError, "native_action_type"):
            groups("minigrid", {})

    @patch("game_conditions.reporting_rules", return_value={
        "textworld": {"group_by": ["split"], "macro_by": "task_name"},
    })
    def test_task_macro_preserves_variation_and_negative_scores(self, _rules):
        from game_reports import report_record
        records = {}
        for key, task in (("a", "boil"), ("b", "boil"), ("c", "freeze")):
            instance = dict(record("textworld", key, "score"), task_name=task, split="test",
                            observation_profile="text-v1")
            records[key] = report_record(instance, "standard", "digest")
        rows = [trial("a", 100, 1), trial("b", 100, 1), trial("c", -100)]
        group = aggregate(rows, records)["benchmarks"]["textworld"]
        self.assertEqual(group["macro_primary_score"], 0)
        self.assertAlmostEqual(group["mean_primary_score"], 100 / 3)
        self.assertEqual(group["families"]["boil"]["valid"], 2)
        self.assertEqual(rows[0]["family"], "a")

    @patch("game_conditions.reporting_rules", return_value={"minigrid": {"group_by": ["family"]}})
    def test_different_game_scales_and_controller_requirements_do_not_pool(self, _rules):
        from game_reports import report_record
        records = {}
        for name in ("empty", "doorkey"):
            instance = dict(record("minigrid", name, "score"), observation_profile="rgb")
            records[name] = report_record(instance, "standard", "digest")
        self.assertEqual(len(aggregate([], records)["benchmarks"]), 2)
        a = dict(record("example", "room", "score"), observation_profile="same")
        records = {x: {**a, "conditions": {"controller": x}} for x in ("manual", "program")}
        self.assertEqual(len(aggregate([], records)["benchmarks"]), 2)

    def test_rejected_replay_keeps_verifier_outcome_only_in_its_own_mode(self):
        from game_reports import grading_issue
        rewards = dict(success=0, result_valid=True, steps=4, primary_score=0, **{"return": 1})
        final = {"success": True, "metrics": {"completion_score": 100}, "steps": 4, "return": 1}
        metrics = {"execution_mode": "privileged", "reason": "bad_trajectory",
                   "submission_error": "actions after episode end",
                   "native_metrics": {"completion_score": 0}, "success": 0}
        def check(mode):
            return grading_issue(rewards, metrics, final, "completion_score", rewards, mode)

        self.assertIsNone(check("privileged"))
        self.assertEqual(check("standard")[0], "evidence")
        metrics["submission_error"] = None
        self.assertEqual(check("privileged")[0], "evidence")

    def test_chess_macro_weights_families_equally_and_omits_incomplete_score(self):
        records = {
            "start": record("chess-v02", "standard-start", "match_points"),
            "french-h": record("chess-v02", "research-h", "match_points"),
            "italian-h": record("chess-v02", "research-h", "match_points"),
            "french-s": record("chess-v02", "research-s", "match_points"),
        }
        rows = [dict(trial(name, score, int(score == 100)), native_metrics={"match_points": score})
                for name, score in zip(records, (100, 50, 50, 50))]
        group = aggregate(rows, records)["benchmarks"]["chess-v02"]
        self.assertEqual(group["mean_primary_score"], 62.5)
        self.assertAlmostEqual(group["macro_primary_score"], 200 / 3)
        self.assertEqual(group["families"]["research-h"]["mean_primary_score"], 50)
        group = aggregate(rows[:-1], records)["benchmarks"]["chess-v02"]
        self.assertEqual(group["missing"], 1)
        self.assertIsNone(group["macro_primary_score"])
        self.assertEqual(group["observed_macro_primary_score"], 75)

    def test_native_score_is_preserved_for_valid_binary_failure(self):
        records = {'c1': record('crafter', 'survival', 'achievement_fraction', 'crafter_achievements'),
                   't1': record('textworld', 'cooking', 'score')}
        result = aggregate([trial('c1', .5), trial('t1', .6)], records)
        self.assertTrue(result['complete'])
        self.assertEqual(result['benchmarks']['crafter']['macro_primary_score'], .5)
        self.assertAlmostEqual(result['benchmarks']['crafter']['crafter_score'], 101 ** .5 - 1)
        self.assertEqual(result['benchmarks']['textworld']['macro_primary_score'], .6)
        self.assertNotIn('overall_score', result)

    def test_score_only_profile_is_not_a_binary_failure_and_preserves_raw_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            (directory / 'verifier').mkdir()
            path = directory / 'result.json'
            raw = json.dumps({'task_name': 'game', 'verifier_result': {'rewards': {
                'success': 0, 'steps': 5, 'return': 765, 'infra_error': 0}}})
            path.write_text(raw)
            (directory / 'verifier/metrics.json').write_text(json.dumps({
                'success_available': False, 'native_metrics': {'score': 765}}))
            row = summarize_trial(path)
            self.assertEqual((row['valid'], row['status'], row['outcome_class']), (True, 'scored', 'native_score'))
            self.assertIsNone(row['success'])
            group = aggregate([row], {'game': record('native', 'park', 'score')})['benchmarks']['native']
            self.assertEqual(group['macro_primary_score'], 765)
            self.assertFalse(group['success_available'])
            self.assertIsNone(group['successes']); self.assertIsNone(group['success_rate'])
            self.assertIsNone(group['families']['park']['successes'])
            self.assertEqual(path.read_text(), raw)
            failed = json.loads(raw); failed['verifier_result']['rewards']['infra_error'] = 1
            path.write_text(json.dumps(failed))
            self.assertFalse(summarize_trial(path)['valid'])
            self.assertEqual(summarize_trial(path)['status'], 'not_a_result')

    def test_binary_success_availability_must_be_consistent_and_boolean(self):
        records = {'a': record('native', 'park', 'score'), 'b': record('native', 'park', 'score')}
        a = {**trial('a', 1), 'success_available': False}
        with self.assertRaisesRegex(ValueError, 'availability'):
            aggregate([a, trial('b', 1)], records)
        with self.assertRaisesRegex(ValueError, 'availability'):
            aggregate([{**a, 'success_available': 0}], {'a': records['a']})

    @patch("game_conditions.reporting_rules", return_value={
        "minigrid": {"group_by": [], "success_available": False},
    })
    def test_native_return_tasks_have_no_win_rate_even_for_nonpositive_scores(self, _rules):
        import task_conventions as tc
        from game_conditions import report_record
        from game_instances import validate_instance

        for name in ('minigrid-doorkey-i01-standard', 'minigrid-empty-random-i01-standard'):
            task = tc.task_dir(name)
            instance = json.loads((task / 'tests/instance.json').read_text())
            validate_instance(instance)
            frozen = report_record(instance, tc.mode_of(task), (task / 'DIGEST').read_text().strip())
            frozen['metric_spec'] = {**frozen['metric_spec'], 'primary': 'native_return'}
            self.assertIs(frozen['success_available'], False)
            game = instance['benchmark']
            empty = aggregate([], {name: frozen})['benchmarks'][game]
            self.assertFalse(empty['complete'])
            self.assertIsNone(empty['successes'])
            for score in (-5, 0, 15):
                with self.subTest(name=name, score=score), tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    verifier = root / 'verifier'
                    verifier.mkdir()
                    rewards = {'success': 0, 'steps': 3, 'return': score, 'primary_score': score,
                               'result_valid': 1, 'infra_error': 0}
                    native = {'native_return': score}
                    raw = json.dumps({'task_name': name, 'verifier_result': {'rewards': rewards}})
                    (root / 'result.json').write_text(raw)
                    (verifier / 'reward.json').write_text(json.dumps(rewards))
                    (verifier / 'metrics.json').write_text(json.dumps({'native_metrics': native}))
                    (verifier / 'final.json').write_text(json.dumps({'metrics': native, 'success': False}))
                    row = summarize_trial(root / 'result.json', record=frozen)
                    self.assertEqual((row['valid'], row['status'], row['outcome_class']),
                                     (True, 'scored', 'native_score'))
                    self.assertIsNone(row['success'])
                    group = aggregate([row], {name: frozen})['benchmarks'][game]
                    self.assertEqual((group['valid'], group['macro_primary_score'], row['return']), (1, score, score))
                    self.assertIs(group['success_available'], False)
                    self.assertIsNone(group['successes'])
                    self.assertIsNone(group['success_rate'])
                    self.assertIsNone(group['families'][instance['family']]['successes'])
                    self.assertEqual((root / 'result.json').read_text(), raw)

    def test_reporting_policy_is_explicit_and_boolean(self):
        import game_conditions
        with patch.object(game_conditions, 'RULES') as rules:
            rules.read_text.return_value = '[minigrid]\ngroup_by = []\nsuccess_available = 0'
            with self.assertRaisesRegex(ValueError, 'reporting rules'):
                game_conditions.reporting_rules.__wrapped__()
        frozen = dict(record('native', 'round', 'score'), success_available=False)
        row = trial('task', 7)
        aggregate([row], {'task': frozen})
        self.assertEqual(row['status'], 'scored')
        with self.assertRaisesRegex(ValueError, 'contradicts'):
            aggregate([dict(trial('task', 7), success_available=True)], {'task': frozen})

    def test_frozen_score_only_labels_do_not_create_binary_losses(self):
        for label in ('not_applicable', 'not_defined', 'no_uniform_binary_success',
                      'no common native binary success'):
            with self.subTest(label=label):
                frozen = record('native', 'round', 'score')
                frozen['metric_spec']['success_label'] = label
                row = trial('task', 0.75)
                group = aggregate([row], {'task': frozen})['benchmarks']['native']
                self.assertEqual(row['status'], 'scored')
                self.assertEqual(row['outcome_class'], 'native_score')
                self.assertIsNone(row['success'])
                self.assertEqual(group['macro_primary_score'], .75)
                self.assertIsNone(group['successes']); self.assertIsNone(group['success_rate'])
                with self.assertRaisesRegex(ValueError, 'contradicts'):
                    aggregate([{**trial('task', .75), 'success_available': True}], {'task': frozen})

    def test_native_success_applicable_flag_and_conflicts(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'result.json'; (path.parent / 'verifier').mkdir()
            path.write_text(json.dumps({'task_name': 'task', 'verifier_result': {'rewards': {
                'success': 0, 'return': 5000, 'steps': 1, 'infra_error': 0}}}))
            metrics = path.parent / 'verifier/metrics.json'
            metrics.write_text(json.dumps({'native_metrics': {'score': 5000, 'success_applicable': False}}))
            row = summarize_trial(path)
            self.assertEqual((row['status'], row['outcome_class']), ('scored', 'native_score'))
            self.assertFalse(row['success_available'])
            for bad in ({'native_metrics': {'success_applicable': 0}},
                        {'success_available': True, 'native_metrics': {'success_applicable': False}}):
                metrics.write_text(json.dumps(bad))
                with self.subTest(bad=bad), self.assertRaises(ValueError): summarize_trial(path)

    def test_missing_infrastructure_and_duplicates_cannot_improve_complete_macro(self):
        records = {f't{i}': record('textworld', 'cooking' if i < 2 else 'treasure', 'score') for i in range(3)}
        rows = [trial('t0', 1, 1), trial('t1', 0, valid=False)]
        result = aggregate(rows, records)['benchmarks']['textworld']
        self.assertFalse(result['complete'])
        self.assertIsNone(result['macro_primary_score'])
        self.assertEqual((result['valid'], result['infra_errors'], result['missing']), (1, 1, 1))
        with self.assertRaises(ValueError):
            aggregate([trial('other', 1)], records)
        with self.assertRaises(ValueError):
            aggregate([trial('t0', 1), trial('t0', 0)], records)

    def test_different_observations_are_never_averaged(self):
        records = {'p': record('game', 'same', 'score'), 's': record('game', 'same', 'score')}
        records['p']['observation_profile'] = 'pixels-v1'
        records['s']['observation_profile'] = 'symbols-v1'
        result = aggregate([trial('p', 10), trial('s', 1)], records)
        self.assertTrue(result['complete'])
        self.assertNotIn('game', result['benchmarks'])
        self.assertEqual(result['benchmarks']['game@pixels-v1']['macro_primary_score'], 10)
        self.assertEqual(result['benchmarks']['game@symbols-v1']['macro_primary_score'], 1)
        partial = aggregate([trial('p', 10)], records)['benchmarks']
        self.assertTrue(partial['game@pixels-v1']['complete'])
        self.assertFalse(partial['game@symbols-v1']['complete'])
        self.assertIsNone(partial['game@symbols-v1']['macro_primary_score'])

    def test_single_observation_preserves_benchmark_key(self):
        records = {'p': record('game', 'same', 'score')}
        records['p']['observation_profile'] = 'pixels-v1'
        group = aggregate([trial('p', 10)], records)['benchmarks']['game']
        self.assertEqual(group['observation_profile'], 'pixels-v1')
        self.assertEqual(group['macro_primary_score'], 10)

    def test_family_macro_weights_families_not_episode_counts(self):
        records = {'a': record('textworld', 'one', 'score'), 'b': record('textworld', 'one', 'score'),
                   'c': record('textworld', 'two', 'score')}
        group = aggregate([trial('a', 1), trial('b', 1), trial('c', 0)], records)['benchmarks']['textworld']
        self.assertAlmostEqual(group['mean_primary_score'], 2 / 3)
        self.assertEqual(group['macro_primary_score'], .5)


if __name__ == '__main__':
    unittest.main()
