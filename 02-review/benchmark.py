"""Measure replay cost by cumulative stage, excluding AI calls and file loading."""
import statistics
import time
from replay import (SEEDS, KEY, INDEPENDENT, load, proposals, strengthen, run, sql, record, audit, digest, EVIDENCE)


def measure(stage, candidates, picks, reviews):
    run.cache_clear()
    start = time.perf_counter()
    stopped = []
    for k,code in candidates.items():
        probes = picks[k].split(',')
        if stage >= 'C':
            probes = list(dict.fromkeys(probes + INDEPENDENT))
        if stage >= 'D':
            probes += strengthen(KEY[k],probes)['extra']
        tests = [record(k,code,p) for p in probes]
        failed = not all(t['passed'] for t in tests)
        opinion = stage >= 'B' and reviews[k].startswith('NG')
        problems = []
        if stage == 'E':
            revision = digest(sql(code))
            receipt = dict(ticket=k,revision=revision,tests=tests,claimed=len(probes),success=not failed)
            if EVIDENCE.get(k)=='stale_revision':
                receipt['revision'] = digest('previous version')
            if EVIDENCE.get(k)=='skipped_test':
                receipt['tests'] = tests[:-1]
            problems = audit(k,revision,probes,receipt)
        if failed or opinion or problems:
            stopped.append(k)
    return (time.perf_counter()-start)*1000, stopped


if __name__=='__main__':
    from replay import experiment
    results=experiment()
    base=load('author')['value']
    candidates=proposals(base)
    for seed,trial in zip(SEEDS,results):
        picks=load('self',seed,base)['value']
        reviews=load('review',seed,base)['value']
        for stage in 'ABCDE':
            samples=[]
            for _ in range(21):
                ms,keys=measure(stage,candidates,picks,reviews)
                assert keys==[r['ticket'] for r in trial['rows'] if r['decision'][stage]!='pass']
                samples.append(ms)
            print(seed, stage, round(statistics.median(samples),3))
