"""Recompute aggregates from local inputs. No assignment files are distributed."""
import csv
import json
from pathlib import Path
import sys
from zipfile import ZipFile
from io import StringIO
from collections import Counter

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from delivery import excerpt
from handoff import audit


def read(path):
    with path.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def budgets(pairs):
    out=[]
    for limit in (300,450,600,750,900,1200,1500,1800,2400,3400,6000):
        counts=[0,0,0]
        for text,primary in pairs:
            assert primary in text
            views=[text[:limit],text[:limit//2]+'...'+text[-(limit-limit//2-3):],excerpt(text,limit)]
            for i,v in enumerate(views):
                assert len(v)<=limit
                counts[i]+=int(primary in v)
        out.append([limit,*counts])
    return out


def reconcile(archive,pairs):
    totals=Counter()
    measured={r['circuit']:float(r['plan_ft'])+float(r['vertical_ft']) for r in pairs}
    assert len(measured)==len(pairs)
    with ZipFile(archive) as z:
        rows=list(csv.reader(StringIO(z.read('wire_schedule.csv').decode('utf-8-sig'))))
    problems=audit('schedule',rows,measured)
    idx=rows[0].index('length_ft')
    key=rows[0].index('circuit')
    assert len(rows)-1==len(measured) and set(r[key] for r in rows[1:])==measured.keys()
    for r in rows[1:]:
        totals['before_ft']+=float(r[idx])
        totals['short']+=int(float(r[idx])<measured[r[key]]-.01)
        totals['lower_bound_ft']+=measured[r[key]]
        r[idx]=str(max(float(r[idx]),measured[r[key]]))
    after=audit('schedule',rows,measured)
    assert len(problems)==len(after)+1
    return dict(totals,before_warnings=len(problems),after_warnings=len(after),
                rows=len(measured),rise_range_ft=[min(float(r['vertical_ft']) for r in pairs),
                                                max(float(r['vertical_ft']) for r in pairs)])


if __name__=='__main__':
    d=Path(sys.argv[1])
    briefs={r['id']:r['text'] for r in json.loads((d/'.linux-home/briefs29.json').read_text(encoding='utf-8'))}
    labels=read(d/'research29/coverage.csv')
    pairs=[(briefs[r['task']],r['primary']) for r in labels if r['primary']!='NONE']
    assert len(labels)==29 and len(pairs)==27
    print(json.dumps(dict(budgets=budgets(pairs), cable=reconcile(
        next((d/'release-v9d/artifacts/lv-cable-sizing').rglob('*.zip')),
        read(d/'full29/cable-rows.csv'))),indent=2))
