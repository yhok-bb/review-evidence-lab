"""Offline replay of paired, cumulative gates. No model calls or network access."""
from functools import lru_cache
import json
from pathlib import Path
import sqlite3
import sys
import time
from design import KEY, FAULTS, MAJOR, EVIDENCE, INDEPENDENT, SEEDS, OPTIONS, PROBES
from design import digest, mutate, proposals, request, sql

ROOT = Path(__file__).resolve().parent
DB = sqlite3.connect(':memory:')
DB.execute('CREATE TABLE docs(id INTEGER PRIMARY KEY, legacy TEXT, title TEXT, hidden INTEGER, score INTEGER)')


def oracle(contract, probe):
    """Independent Python evaluation of the ticket, no SQL or candidate inspection."""
    word, rows = PROBES[probe]
    col, match, empty, hidden, order, page = map(int, contract)
    accepted = []
    for ident, old, new, archived, score in rows:
        if hidden and archived:
            continue
        val = new
        if (col and new is None) or (col == 2 and new == ''):
            val = old
        if word == '':
            keep = not empty
        else:
            keep = val is not None and (word in val, val.startswith(word), word == val)[match]
        if keep:
            accepted.append((ident,score))
    keys = [lambda r:r[0], lambda r:-r[0], lambda r:(-r[1],r[0]), lambda r:(-r[1],-r[0])]
    ids = [i for i,_ in sorted(accepted,key=keys[order])]
    return [ids,ids[:3],ids[3:6]][page]


@lru_cache(None)
def run(code, probe):
    word, rows = PROBES[probe]
    DB.execute('DELETE FROM docs')
    DB.executemany('INSERT INTO docs VALUES (?,?,?,?,?)',rows)
    return [r[0] for r in DB.execute(sql(code),{'q':word})]


def record(k, code, probe):
    observed, expected = run(code,probe), oracle(KEY[k],probe)
    return dict(probe=probe,observed=observed,expected=expected,passed=observed==expected)


def strengthen(contract, baseline):
    # For every single-setting mutant, find a witness without seeing the test candidate.
    alternatives = [mutate(contract,i,d) for i,choices in enumerate(OPTIONS)
                    for d in range(len(choices)) if str(d)!=contract[i]]
    extra, killed, unresolved = [], [], []
    for variant in alternatives:
        def differs(p):
            return run(variant,p) != oracle(contract,p)
        if any(map(differs,baseline)):
            killed.append(variant)
            continue
        witness = next((p for p in PROBES if differs(p)), None)
        if witness is None:
            unresolved.append(variant)
        elif witness not in extra:
            extra.append(witness)
    return dict(total=len(alternatives),killed_before=len(killed),
                killed_after=len(alternatives)-len(unresolved),unresolved=unresolved,extra=extra)


def load(role, seed=0, base=None):
    answer = json.loads((ROOT/f'{role}{seed}.json').read_text(encoding='utf-8'))
    assert digest(request(role,seed,base)) == answer['prompt_hash']
    assert set(answer['value']) == set(KEY)
    return answer


def audit(k, revision, required, receipt):
    errors = []
    if receipt['ticket']!=k:
        errors.append('ticket')
    if revision != receipt['revision']:
        errors.append('revision')
    if required!=[r['probe'] for r in receipt['tests']]:
        errors.append('scope')
    if len(receipt['tests'])!=receipt['claimed']:
        errors.append('count')
    if receipt['success'] != all(r['passed'] for r in receipt['tests']):
        errors.append('status')
    return errors


def evaluate(k, code, picks, opinion):
    own = [v.strip() for v in picks.replace('、',',').split(',')]
    assert len(own)==len(set(own))==2 and set(own)<=set(PROBES), (k,own)
    assert opinion.startswith(('OK','NG')), opinion
    initial = list(dict.fromkeys(own+INDEPENDENT))
    mutation = strengthen(KEY[k],initial)
    full = initial+mutation['extra']
    log = [record(k,code,p) for p in full]
    revision = digest(sql(code))
    receipt = dict(ticket=k,revision=revision,tests=log,claimed=len(full),success=all(r['passed'] for r in log))
    # Artificial handoff failures. The actual run above is preserved separately.
    if EVIDENCE.get(k)=='stale_revision':
        receipt['revision'] = digest('previous version')
    if EVIDENCE.get(k)=='skipped_test':
        receipt['tests'] = log[:-1]
    issues = audit(k,revision,full,receipt)
    gates = {}
    for stage,n in zip('ABCDE',(len(own),len(own),len(initial),len(full),len(full))):
        failure = any(not t['passed'] for t in log[:n])
        flagged = stage!='A' and opinion.startswith('NG')
        missing = stage=='E' and bool(issues)
        # Reproducible defects go to the author. Evidence gaps go back for a new run.
        gates[stage] = ('fix' if failure else 'rerun' if missing else 'human' if flagged else 'pass')
    return dict(ticket=k,sql=sql(code),revision=revision,own=own,review=opinion,mutation=mutation,
                tests=log,receipt=receipt,audit=issues,decision=gates)


def stats(rows, stage):
    decisions = {r['ticket']:r['decision'][stage] for r in rows}
    stopped = {k for k,v in decisions.items() if v!='pass'}
    bad, gaps = set(FAULTS),set(EVIDENCE)
    return dict(detected=len(stopped & bad),code_missed=sorted(bad-stopped),
                major_missed=sorted(MAJOR-stopped),evidence_stopped=len(stopped & gaps),
                unsafe=sorted((bad|gaps)-stopped),false_alarm=sorted(stopped-bad-gaps),
                human=sorted(k for k,v in decisions.items() if v=='human'),
                fixes=sum(v=='fix' for v in decisions.values()),
                reruns=sum(v=='rerun' for v in decisions.values()))


def experiment():
    author = load('author')
    base = author['value']
    assert base==KEY
    versions = proposals(base)
    assert set(FAULTS).isdisjoint(EVIDENCE)
    assert all(run(c,p)==oracle(c,p) for c in base.values() for p in PROBES)
    assert {k for k,c in versions.items() if any(run(c,p)!=oracle(KEY[k],p) for p in PROBES)}==set(FAULTS)
    out = []
    for seed in SEEDS:
        own, review = [load(role,seed,base) for role in ('self','review')]
        rows = [evaluate(k,c,own['value'][k],review['value'][k]) for k,c in versions.items()]
        out.append(dict(seed=seed,rows=rows,summary={s:stats(rows,s) for s in 'ABCDE'}))
    return out


if __name__=='__main__':
    started=time.perf_counter()
    results=experiment()
    print('SQLite',sqlite3.sqlite_version,'Python',sys.version.split()[0],'seconds',round(time.perf_counter()-started,4))
    for item in results:
        print('seed',item['seed'])
        for method,values in item['summary'].items():
            print(method,values)
        print({k:sum(row['mutation'][k] for row in item['rows']) for k in ('total','killed_before','killed_after')})
    if '--save' in sys.argv:
        (ROOT/'evidence.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
