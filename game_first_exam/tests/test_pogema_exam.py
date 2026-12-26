"""Check practice/sealing semantics without exposing or depending on release holdouts."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
BENCH = ROOT/'game_first_exam/benchmarks/pogema'
sys.path[:0] = [str(BENCH/'vendor'),str(BENCH),str(ROOT/'game_first_exam/runtime')]
import exam_server
from exam_pools import practice_seed
from metric_rules import validate_batch
from server import digest


class PracticeExamTests(unittest.TestCase):
    def exam(self):
        # Build only the clock/candidate side of the service. Formal tests use synthetic evidence.
        exam = exam_server.Exam.__new__(exam_server.Exam)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        exam.output = Path(tmp.name)
        exam.deadline = exam.candidate = exam.sha = exam.seal_reason = None
        exam.practice = exam.last = None
        exam.registrations = exam.attempts = 0
        return exam

    def test_last_valid_candidate_survives_invalid_or_missing_final_submit(self):
        with patch.object(exam_server,'dispatch',return_value={'valid': True}), patch('time.monotonic',return_value=100):
            exam = self.exam()
            for source in ('a','b'):
                status = exam.command('/candidate',{'source':source})
            expected = hashlib.sha256(b'b').hexdigest()
            self.assertEqual(status['candidate_sha256'],expected)
            with self.assertRaises(ValueError):
                exam.command('/candidate',{'source':'界'*2731})
            with patch.object(exam_server,'dispatch',return_value={'valid':False}), self.assertRaises(ValueError):
                exam.command('/candidate',{'source':'invalid'})
        with patch('time.monotonic',return_value=700):
            with self.assertRaises(ValueError):
                exam.command('/candidate',{'source':'late'})
        self.assertEqual(exam.seal_reason,'deadline')
        self.assertEqual((exam.output/'sealed.py').read_text(),'b')
        self.assertEqual(exam.registrations,2)

    def test_registration_must_finish_before_deadline(self):
        for start, end in ((599.999, 599.999), (600, 600), (600.001, 600.001), (599.999, 600.001)):
            with self.subTest(start=start, end=end):
                exam = self.exam()
                exam.deadline = 600
                exam.candidate = "original"
                with patch("time.monotonic", return_value=start) as clock:
                    def validate(request):
                        clock.return_value = end
                        return {"valid": True}

                    with patch.object(exam_server, "dispatch", side_effect=validate):
                        if end < 600:
                            exam.command("/candidate", {"source": "replacement"})
                            self.assertEqual(exam.candidate, "replacement")
                        else:
                            with self.assertRaises(ValueError):
                                exam.command("/candidate", {"source": "replacement"})
                            self.assertEqual(exam.seal_reason, "deadline")
                            self.assertEqual((exam.output / "sealed.py").read_text(), "original")

    def test_early_submit_is_idempotent_and_practice_indices_bounded(self):
        exam = self.exam()
        with self.assertRaises(ValueError):
            exam.command('/finish',{})
        with patch.object(exam_server,'dispatch',return_value={'valid':True}):
            exam.command('/candidate',{'source':'ok'})
            self.assertTrue(exam.command('/finish',{})['sealed'])
            self.assertTrue(exam.command('/finish',{})['sealed'])
            with self.assertRaises(ValueError):
                exam.command('/practice',{'source':'ok','index':1})
        self.assertEqual(len({practice_seed(n,i) for n in (16,32) for i in range(64)}),128)
        for i in (-1,64,True,'1'):
            with self.assertRaises(ValueError):
                practice_seed(16,i)

    def test_validator_binds_all_ten_rows_code_and_arrival_grades(self):
        rows = [dict(seed=i,initial=str(i),layout=str(i),index=i+1,policy_sha256='a'*64,steps=64,
                     arrived=1,arrival_steps=[16]+[None]*15,failed=False,ISR=1/16,CSR=0,
                     native=dict(ISR=1/16,CSR=0,ep_length=61.0)) for i in range(10)]
        cfg = dict(num_agents=16,initial_state_sha256=digest([{k:r[k] for k in ('seed','initial','layout')} for r in rows]))
        final = dict(steps=640,success=False,metrics=dict(episodes=rows,policy_sha256='a'*64,ISR=1/16,CSR=0))
        final['return']=10
        validate_batch(final,cfg)
        for key,value in [('seed',90),('policy_sha256','b'*64),('ISR',0.5),('arrival_steps',[0]*16)]:
            changed=copy.deepcopy(final)
            changed['metrics']['episodes'][1][key]=value
            with self.assertRaises(ValueError):
                validate_batch(changed,cfg)
        rows.pop()
        with self.assertRaises(ValueError):
            validate_batch(final,cfg)


if __name__=='__main__':
    unittest.main()
