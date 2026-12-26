"""Host-side tests for full-suite eligibility and equal-paper ranking."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts'), str(ROOT / 'game_first_exam/benchmarks/billiards')]

from game_conditions import report_record
from game_reports import aggregate
from ranking import ranked_score


class BilliardsRanking(unittest.TestCase):
    def setUp(self):
        self.digests, self.records, self.rows = {}, {}, []
        for task in (ROOT / 'game_first_exam/tasks/billiards').glob('billiards-*-standard'):
            instance = json.loads((task / 'tests/instance.json').read_text())
            digest = (task / 'DIGEST').read_text().strip()
            self.digests[task.name] = digest
            record = report_record(instance, 'standard', digest)
            record['instruction'] = dict(exam_digest=digest, agent_type='coding', selected_by='agent_type',
                                         source='instruction.md', extra_instructions=[], effective_sha256='fixture')
            self.records[task.name] = record
            value = int(instance['family'] == 'snooker')
            self.rows.append(dict(task=task.name, success=value, steps=1, valid=True,
                                  resource_enforced=1, native_metrics={'exam_fraction': value}))

    def report(self, rows, records):
        return dict(aggregate(rows, records), tasks=records, trials=rows, report_status='complete',
                    require_isolation=True, score_complete=True, evidence_complete=True,
                    harbor_version='0.31.0', model='fixture', agent='codex')

    def test_macro_and_eligibility(self):
        report = self.report(self.rows, self.records)
        self.assertEqual(ranked_score(report, self.digests), 0.25)
        self.assertEqual(report['benchmarks']['billiards']['mean_primary_score'], 12 / 66)
        for change in ({'evidence_complete': False}, {'agent': 'oracle'}, {'require_isolation': False}):
            with self.assertRaises(ValueError):
                ranked_score({**report, **change}, self.digests)
        self.rows[0]['resource_enforced'] = 0
        with self.assertRaises(ValueError):
            ranked_score(report, self.digests)
        self.rows[0]['resource_enforced'] = 1
        self.records[self.rows[0]['task']]['instruction']['exam_digest'] = 'stale'
        with self.assertRaises(ValueError):
            ranked_score(report, self.digests)

    def test_filtered_job_and_missing_or_duplicate_attempts(self):
        name = self.rows[0]['task']
        subset = self.report(self.rows[:1], {name: self.records[name]})
        self.assertTrue(subset['complete'])
        with self.assertRaises(ValueError):
            ranked_score(subset, self.digests)
        missing = aggregate(self.rows[1:], self.records)
        self.assertIsNone(missing['benchmarks']['billiards']['macro_primary_score'])
        with self.assertRaises(ValueError):
            aggregate(self.rows + self.rows[:1], self.records)


if __name__ == '__main__':
    unittest.main()
