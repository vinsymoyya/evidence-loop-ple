"""Controlled planar, DXF and delivery experiments. No evaluator or task access."""
from pathlib import Path
from random import Random
from collections import Counter
import csv
import io
import json
import math
import os
import sys
import tempfile
from zipfile import ZipFile
from shapely.geometry import LineString, Polygon, box

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from corridor import route,metrics
from collect import measure,link_paths
from handoff import audit,prefer,sheets
from layout import run


def sweep():
    rng=Random(312)
    bounds=[(0,0),(100,0),(100,60),(0,60)]
    a,b=(3,25,9,31),(91,25,97,31)
    widths=[0,1,3,6]
    counts=Counter()
    stats={str(w):dict(found=0,valid=0,penetrations_at_3m=0) for w in widths}
    examples=[]
    for case in range(100):
        obstacles=[]
        for x in (18,33,48,63,78):
            y=rng.randrange(6,55)
            gap=rng.choice([1,2,4,7,10])
            obstacles.extend([(x,0,x+4,y-gap/2),(x,y+gap/2,x+4,60)])
        def verify(path,rad,obs=obstacles):
            line=LineString(path)
            strip=line.buffer(rad,cap_style=3,join_style=2) if rad else line
            return (Polygon(bounds).covers(strip) and
                all(not strip.relate_pattern(box(*r),'T********') for r in obs)
                and not line.relate_pattern(box(*a),'T********')
                and not line.relate_pattern(box(*b),'T********'))
        for w in widths:
            s=stats[str(w)]
            path=route(a,b,obstacles,w/2,bounds)
            if path:
                s['found']+=1
                s['valid']+=int(verify(path,w/2))
                s['penetrations_at_3m']+=int(not verify(path,1.5))
            # For a positive width and square turns, equality is permitted.
            assert bool(path)==all(obstacles[i+1][1]-obstacles[i][3]>=w
                                   for i in range(0,len(obstacles),2))
        path=route(a,b,obstacles,0.5,bounds)
        assert path
        for transform in ('reverse','translate','scale','permute'):
            def move(x,y):
                if transform=='scale':return 3*x,3*y
                if transform=='translate':return x+103,y-55
                return x,y
            def remap(o):return (*move(*o[:2]),*move(*o[2:]))
            source,target=(b,a) if transform=='reverse' else (a,b)
            obs=list(reversed(obstacles)) if transform=='permute' else obstacles
            scale=3 if transform=='scale' else 1
            changed=route(remap(source),remap(target),list(map(remap,obs)),0.5*scale,[move(*p) for p in bounds])
            length,n=metrics(path)
            counts[transform]+=int(changed is not None and metrics(changed)==(length*scale,n))
    assert all(s['valid']==s['found'] for s in stats.values())
    assert sum(counts.values())==400
    # Separate population of offset blocks, where longer paths may buy simpler turns.
    rng=Random(517)
    deltas=[]
    for case in range(120):
        obs=[]
        for x in (17,32,47,62,77):
            y=rng.randrange(6,39)
            obs.append((x,y,x+6,y+rng.randrange(8,19)))
        p=route(a,b,obs,1,bounds)
        q=route(a,b,obs,1,bounds,8)
        assert p and q and verify(p,1,obs) and verify(q,1,obs)
        d,n=metrics(p)
        e,m=metrics(q)
        assert e>=d and e+8*m<=d+8*n
        deltas.append((e-d,n-m))
        if n>m:
            examples.append((case,d,n,e,m))
    return dict(clearance=stats,transform=dict(counts),bend=dict(cases=len(deltas),
                improved=len(examples),extra_m=sum(x for x,_ in deltas),
                turns_saved=sum(x for _,x in deltas),example=examples[:1]))


def drawings():
    checked=0
    error=0
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/'layout.dxf'
        # One 5 ft straight segment followed by a 10 ft chord. Explicit 3 ft vertical.
        for code,scale in [(1,12),(2,1),(4,304.8),(5,30.48),(6,0.3048)]:
            for angle in (0,30,90,180,270,-30,-90,-180,-270):
                theta=math.radians(angle)
                expected=8+(10 if not theta else 5*theta/math.sin(theta/2))
                for unit,h in [('ft',3),('in',36),('m',0.9144),('cm',91.44),('mm',914.4)]:
                    pairs=[(0,'SECTION'),(2,'HEADER'),(9,'$INSUNITS'),(70,code),(0,'ENDSEC'),
                           (0,'SECTION'),(2,'ENTITIES'),(0,'LWPOLYLINE'),(8,'route-S1'),
                           (90,3),(10,0),(20,0),(10,5*scale),(20,0),(42,math.tan(theta/4)),
                           (10,15*scale),(20,0),(0,'TEXT'),(8,'ID'),(10,0),(20,0),
                           (1,f'S1 rise {h} {unit}'),(0,'ENDSEC'),(0,'EOF')]
                    f.write_text(''.join(f'{k}\n{v}\n' for k,v in pairs))
                    doc=measure(f)
                    item,=link_paths([doc])
                    error=max(error,abs(item['distance_ft']-expected))
                    checked+=1
        assert not list(link_paths([doc,doc]))
        assert not list(link_paths([dict(doc,INSUNITS='0')]))
        assert not list(link_paths([dict(doc,annotations=[])]))
        assert error<0.00001
    return dict(cases=checked,worst_error_ft=round(error,9),abstentions=3)


def packages(root):
    results=[]
    spans=Counter()
    for p in sorted(root.rglob('*.zip')):
        with ZipFile(p) as z:
            for n in sorted(z.namelist()):
                if n.endswith('xlsx'):
                    for key,rows in sheets(io.BytesIO(z.read(n))):
                        messages=audit(key,rows,{})
                        if rows and {'start_ft','end_ft','length_ft'}<=set(rows[0]):
                            idx=[rows[0].index(k) for k in ('start_ft','end_ft','length_ft')]
                            for r in rows[1:]:
                                start,end,width=[float(r[k]) for k in idx]
                                spans['tested']+=1
                                spans['agree']+=int(abs(end-start-width)<=1e-5)
                        results.append((len(rows)-1,len(messages),sum('nonnumeric' in m for m in messages)))
    return dict(spans=dict(spans),sheets=len(results),header_only=sum(n==0 for n,_,_ in results),
                numeric_alerts=sum(c for _,_,c in results),flagged=sum(bool(n) for _,n,_ in results))


def retries():
    first=dict(files=['schedule','basis'],count=2,failed=False)
    cases=[
        (dict(files=['schedule'],count=0,failed=False),False),
        (dict(files=['schedule','basis'],count=0,failed=True),False),
        (dict(files=['schedule','basis'],count=2,failed=False),False),
        (dict(files=['schedule','basis'],count=1,failed=False),True),
        (dict(files=['schedule','basis','extra'],count=3,failed=False),False),
        (dict(files=['schedule','basis','extra'],count=2,failed=False),True),
        (None,False), (dict(files=[],count=0,failed=False),False)]
    for c,expected in cases:
        assert prefer(first,c)==expected
    assert prefer(None,first)
    assert audit('trial',[['circuit','length_ft'],['D','10']],{'D':11})
    assert not audit('trial',[['circuit','length_ft'],['D','12']],{'D':11})
    return dict(retry_cases=len(cases),accepted=sum(expected for _,expected in cases))


if __name__=='__main__':
    root=Path(sys.argv[1])
    assert (root/'manifest.json').is_file()
    print(json.dumps(dict(layout=run(root),routing=sweep(),drawings=drawings(),
                          packages=packages(root),selection=retries()),indent=2))
