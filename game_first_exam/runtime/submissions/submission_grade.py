"""Native independent grading of collected source/design files, never agent scores."""
import hashlib
import json
import math
import os
import stat
import time
from pathlib import Path
from submission_config import validate_instance, failure_score
from sandbox import Sandbox, SubmissionError
from adapter import evaluate


def grade(instance, source, output):
    validate_instance(instance)
    output = Path(output);output.mkdir(parents=True,exist_ok=True);output.chmod(0o700)
    source = Path(source)
    start = time.monotonic()
    sandbox = Sandbox('/tmp/game-submission')
    primary = instance['metric_spec']['primary']
    hashes = {}
    try:
        for name in instance['submission_files']:
            path = source/name
            try:info = path.lstat()
            except FileNotFoundError:raise SubmissionError('missing submission: '+name)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or not 0 < info.st_size <= 1024*1024:
                raise SubmissionError('invalid submission file: '+name)
            hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        metrics = evaluate(instance,source,output,sandbox)
        score = metrics[primary]
        if type(score) not in (int,float) or not math.isfinite(score) or type(metrics['success']) is not bool:
            raise RuntimeError('invalid native grader result')
        error = None
    except SubmissionError as exc:
        metrics = {primary:failure_score(instance),'success':False,'submission_valid':False,'message':str(exc),'steps':0}
        error = None
    except Exception as exc:
        metrics = {primary:None,'success':False,'message':type(exc).__name__+': '+str(exc),'steps':0}
        error = 'environment'
    finally:
        sandbox.close()
    final = {'schema':instance['protocol'],'benchmark':instance['benchmark'],'family':instance['family'],
             'instance_sha256':hashlib.sha256(json.dumps(instance,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
             'submission_sha256':hashes,'success':metrics['success'],'result_valid':error is None,
             'reason':'submission_evaluated' if error is None else 'environment_error',
             'error_category':error,'elapsed_seconds':time.monotonic()-start,'metrics':metrics}
    rewards = {'success':int(metrics['success']),'primary_score':metrics[primary],
               'steps':metrics.get('steps',0),'return':metrics[primary] or 0,
               'result_valid':error is None,'infra_error':int(error is not None),
               'environment_error':int(error is not None),'sim_error':0,'graded_by_submission':1}
    if error is not None:
        rewards.pop('primary_score')
    (output/'final.json').write_text(json.dumps(final,indent=2,allow_nan=False)+'\n')
    (output/'metrics.json').write_text(json.dumps({'error_category':error,'native_metrics':metrics},indent=2,allow_nan=False)+'\n')
    (output/'reward.json').write_text(json.dumps(rewards,indent=2,allow_nan=False)+'\n')
    return rewards


if __name__ == '__main__':
    grade(json.loads(Path('/tests/instance.json').read_text()),'/app/output','/logs/verifier')
