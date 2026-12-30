"""Trace a documented threshold to bracketing samples in an engineering log.

Use only explicit limits with recognizable units and an identifiable channel.
The observations are provisional: the caller must review controlling revisions.
"""
import csv
import math
import re
from collections import defaultdict

THERMAL=re.compile(
    r'(?<![\d.])(\d+(?:\.\d+)?)\s*(?:°\s*|deg(?:rees?)?\s*)?([CF])\b',re.I)
MEAN=r'\b(?:avg|average|mean)\b'
PEAK=r'\b(?:max|maximum|peak|single[ -]point|any (?:one|single|point))\b'


def channel(text):
    text=text.replace('_',' ').lower()
    avg=bool(re.search(MEAN,text))
    high=bool(re.search(PEAK,text))
    return ('mean' if avg else 'max') if avg!=high else None


def candidates(filename,text):
    for line in text.splitlines():
        if not re.search(r'limit|criterion|threshold|shall|must|exceed|rise|allowable',line,re.I):continue
        if re.search(r'superseded|obsolete|example only',line,re.I):continue
        for clause in re.split(r'[;\n]|(?<!\d)\.\s+|\s+(?:and|while|versus)\s+',line):
            kind=channel(clause)
            if kind is None:continue
            hits=THERMAL.findall(clause)
            if len(hits)!=1:continue
            # Exclude baselines, observed readings and other numbers which
            # share a sentence with the actual criterion.
            before=clause[:THERMAL.search(clause).start()]
            if re.search(r'\b(?:initial|ambient|baseline|measured|recorded)\b[^,;]{0,32}$',before,re.I):continue
            if not re.search(r'\b(?:exceed|limit|criterion|threshold|shall|must|allowable|maximum permitted)\b',clause,re.I):continue
            value,unit=hits[0]
            rise=bool(re.search(r'\brise\b|\babove (?:the )?(?:initial|ambient|baseline)\b|ΔT',clause,re.I))
            absolute=bool(re.search(r'absolute|fixed temperature',clause,re.I))
            if rise==absolute:continue
            yield filename,kind,float(value),unit.upper(),rise,clause.strip()[:130]


def table(data):
    raw=[s for s in data.splitlines() if s.strip() and not s.lstrip().startswith(('#','//',';'))]
    if len(raw)<3:return
    delim=max([',','\t',';'],key=raw[0].count)
    reader=csv.reader(raw,delimiter=delim)
    header=[v.strip() for v in next(reader)]
    if len(header)>80 or len(header)!=len(set(header)):return
    axes=[i for i,v in enumerate(header) if re.fullmatch(r'(?:time|elapsed|t)[_\s(\[]+(?:s|sec|min|minutes?|hours?|h)(?:\]|\))?',v,re.I)]
    if len(axes)!=1:return
    clock=axes[0]
    cols={}
    for i,v in enumerate(header):
        unit=re.search(r'(?:_|\s|°)(C|F)\b',v,re.I)
        if not unit or not channel(v) or re.search(r'delta|rise|rate|change|slope',v,re.I):continue
        cols[i]=unit[1].upper()
    if not cols:return
    rows=[]
    try:
        for row in reader:
            if len(row)!=len(header):return
            sample={i:float(row[i]) for i in [clock,*cols]}
            if not all(math.isfinite(v) for v in sample.values()):return
            if rows and sample[clock]<=rows[-1][clock]:return
            rows.append(sample)
    except (ValueError,csv.Error):return
    if len(rows)<2:return
    return header,clock,cols,rows


def trace(data,rule):
    parsed=table(data)
    if not parsed:return
    header,clock,cols,rows=parsed
    name,kind,level,unit,rise,quote=rule
    options=[i for i in cols if channel(header[i])==kind]
    if len(options)!=1:return
    i=options[0]
    if rise and rows[0][clock]!=0:return
    if unit!=cols[i]:
        if unit=='F': level=(level-(0 if rise else 32))*5/9
        else: level=level*9/5+(0 if rise else 32)
    if rise:level+=rows[0][i]
    if rows[0][i]>=level:return
    for left,right in zip(rows,rows[1:]):
        if left[i]<level<=right[i]:
            fraction=(level-left[i])/(right[i]-left[i])
            at={j:left[j]+fraction*(right[j]-left[j]) for j in left}
            return dict(source=name,criterion=quote,field=header[i],target=level,
                        initial=rows[0][i],axis=header[clock],crossing=at[clock],
                        bracket=[(r[clock],r[i]) for r in [left,right]],
                        simultaneous={header[k]:at[k] for k in cols if cols[k]==cols[i]})


def findings(inputs):
    logs=[(name,data) for name,data in inputs if name.lower().endswith(('.csv','.tsv')) and table(data)]
    if not logs:return ''
    rules=[r for name,data in inputs for r in candidates(name,data)]
    results=[]
    seen=set()
    for file,data in logs:
        for rule in rules[:40]:
            check=trace(data,rule)
            if not check:continue
            key=(file,check['field'],check['target'])
            if key in seen:continue
            seen.add(key)
            a,b=check['bracket']
            other=' '.join(f'{name}={v:.4f}' for name,v in check['simultaneous'].items())
            results.append(f"{file} | {check['source']} | {check['criterion']}\n"
                           f"{check['field']} initial={check['initial']:g} target={check['target']:g} "
                           f"linear first upward crossing {check['axis']}={check['crossing']:.5f} "
                           f"via {a} to {b}. At crossing {other}")
            if len(results)>=5:break
        if len(results)>=5:break
    if not results:return ''
    return "Candidate crossings, verify applicability and amendment order.\n"+'\n'.join(results)
