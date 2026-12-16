"""Post-hoc controls. These results do not change the frozen A–E scores."""
from itertools import combinations
from replay import PROBES, FAULTS, KEY, load, experiment, oracle, run, proposals, INDEPENDENT, strengthen


def pair_baseline():
    # Same effort as A: exactly two different probes for each ticket.
    base = load('author')['value']
    versions = proposals(base)
    pairs = list(combinations(PROBES, 2))
    counts = {k:sum(any(run(versions[k],p)!=oracle(KEY[k],p) for p in pair) for pair in pairs)
              for k in FAULTS}
    return counts,len(pairs)


def additional_witnesses(results):
    # The smallest page-2 example needs four matching rows. Hide the first one.
    probe = 'followup'
    assert probe not in PROBES
    PROBES[probe] = ('A',[(i,None,'A',int(i==1),10-i) for i in range(1,5)])
    try:
        survivors = set((r['ticket'],v) for trial in results for r in trial['rows']
                        for v in r['mutation']['unresolved'])
        out = []
        for k,v in sorted(survivors):
            expected = oracle(KEY[k],probe)
            observed = run(v,probe)
            assert expected!=observed
            out.append(dict(ticket=k,mutant=v,expected=expected,observed=observed))
        return out
    finally:
        del PROBES[probe]
        run.cache_clear()


def without_review():
    """Remove both reviewer verdicts and author-selected tests. Freeze tests before proposing changes."""
    suites = {k:INDEPENDENT + strengthen(contract,INDEPENDENT)['extra'] for k,contract in KEY.items()}
    versions = proposals(load('author')['value'])
    def failures(cases):
        return [k for k,c in versions.items() if any(run(c,p)!=oracle(KEY[k],p) for p in cases[k])]
    return failures(dict.fromkeys(KEY,INDEPENDENT)),failures(suites)


if __name__=='__main__':
    print('No reviewer or author test selection: C only vs C + mutation',without_review())
    results = experiment()
    counts, n = pair_baseline()
    print('Pair universe',n,'detectable pairs per fault',counts)
    print('Expected detections when choosing uniformly',sum(counts.values())/n)
    print('Follow-up on survivors',additional_witnesses(results))
