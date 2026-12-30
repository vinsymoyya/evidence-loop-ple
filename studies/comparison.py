"""Recompute the paired study and token/grade accounting, without model calls.

python studies/comparison.py
    Recompute from published, anonymised response categories and counts.
python studies/comparison.py PATH_TO_AUTHORIZED_LOCAL_REVIEW
    Rebuild the counts from metering.csv, coverage.csv, the brief text and
    the trial ledger. Original files are required only for this second mode.
"""
from pathlib import Path, PurePosixPath
from collections import Counter
import csv
import hashlib
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from delivery import destinations, excerpt

ARMS = ('GPT_head','GPT_indexed','Qwen_head','Qwen_indexed')
def read(p):
    with p.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

def rebuild(root):
    raw = json.loads((root/'.linux-home/briefs29.json').read_text(encoding='utf8'))
    texts = {r['id']:r['text'] for r in raw}
    meter = read(root/'research29/metering.csv')
    labels = read(root/'research29/coverage.csv')
    assert len(texts)==len(labels)==29 and set(texts)=={r['task'] for r in labels}
    assert len(meter)==len({(r['id'],r['arm']) for r in meter})==116
    assert {(r['id'],r['arm']) for r in meter}=={(k,a) for k in texts for a in ARMS}
    tokens = Counter()
    for m in meter:
        t = texts[m['id']]
        shown = t[:900] if m['arm'].endswith('_head') else excerpt(t)
        assert hashlib.sha256(shown.encode()).hexdigest()==m['sha256']
        tokens[m['arm']] += int(m['input'])+int(m['output'])
    groups = Counter()
    for r in labels:
        t = texts[r['task']]
        choices = destinations(t)
        eligible = len(choices)==1 and not choices[0].endswith('/')
        # Adjudication only. The policy itself uses no target names.
        if eligible:
            assert PurePosixPath(choices[0]).name==r['primary']
        archive = r['primary'].lower().endswith('.zip')
        if archive:
            assert r['primary'] in excerpt(t)
        groups[(archive,eligible,*(r[a] for a in ARMS))] += 1
    manifest = json.loads((root/'release-v9d/artifacts/manifest.json').read_text())
    trials = read(root/'full29/trials.csv')
    selected = []
    for task,v in manifest['tasks'].items():
        t, = [t for t in trials if t['task']==task and t['run']==v['run']]
        assert t['measured']=='True' and float(t['grade'])==float(v['reward'])
        selected.append(dict(task=task,tokens=int(t['input'])+int(t['output']),
                             files=len(v['files']),grade=float(v['reward'])))
    assert len(selected)==7
    return dict(tokens=dict(tokens),groups=[dict(zip=('ZIP' if z else 'other'),sole=e,
                errors=dict(zip(ARMS,values)),n=n) for (z,e,*values),n in sorted(groups.items())],
                selected=sorted(selected,key=lambda t:t['tokens']))

def measure(data):
    g=data['groups']
    assert sum(t['n'] for t in g)==29
    assert all(v in ('pass','app','file','both') for t in g for v in t['errors'].values())
    counts = {}
    for a in ARMS:
        counts[a] = dict(exact=sum(t['n'] for t in g if t['errors'][a]=='pass'),
            zip_exact=sum(t['n'] for t in g if t['zip']=='ZIP' and t['errors'][a]=='pass'),
            guarded=sum(t['n'] for t in g if t['errors'][a]=='pass' or
                        (t['sole'] and t['errors'][a]=='file')), tokens=data['tokens'][a])
    gains=Counter()
    for t in g:
        pair=[m for m in ('GPT','Qwen') if t['errors'][m+'_head']!='pass' and
              t['errors'][m+'_indexed']=='pass']
        gains['+'.join(pair) or 'neither']+=t['n']
    rows=data['selected']
    credited=sum(t['grade'] for t in rows)
    peak=max(t['grade'] for t in rows)
    bound=max(t['tokens'] for t in rows if t['grade']>0)
    return dict(arms=counts,shared_gains=dict(gains),guard_eligible=sum(t['n'] for t in g if t['sole']),
        zip_n=sum(t['n'] for t in g if t['zip']=='ZIP'),spend=sum(t['tokens'] for t in rows),
        highest_credit_share=round(peak/credited,6),threshold=bound,
        cost_above_threshold=sum(t['tokens'] for t in rows if t['tokens']>bound),
        mean29=round(credited/29,8),without_largest=round((credited-peak)/29,8),
        coverage_curve=[[r['tokens'],round(sum(t['grade'] for t in rows if t['tokens']<=r['tokens'])/29,8)]
                        for r in rows])

if __name__=='__main__':
    data=rebuild(Path(sys.argv[1])) if len(sys.argv)>1 else json.loads((HERE/'comparison.json').read_text())
    summary=measure(data)
    print(json.dumps(dict(observed=data,summary=summary) if len(sys.argv)>1 else summary,indent=2))
