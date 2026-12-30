"""Offline measurements for the restricted rectangular IFC dialect of the writer."""
from copy import deepcopy
import json
import math
from pathlib import Path
import sys
from collections import Counter

import ifcopenshell
from ifcopenshell.util.element import get_psets, get_parts
from ifcopenshell.util.placement import get_local_placement
from ifcopenshell.validate import validate, json_logger
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from exports import ifc
from corridor import connect, metrics, power_line, connection_review


def parse(model):
    buildings=[]
    for b in model.by_type('IfcBuilding'):
        solid=b.Representation.Representations[0].Items[0]
        pts=solid.SweptArea.OuterCurve.Points
        x,y=pts[0].Coordinates
        u,v=pts[2].Coordinates
        pset=next(iter(get_psets(b).values()))
        keys=[k for k in pset if k!='id']
        tag,kind,phase,h,gfa=[pset[k] for k in keys]
        count=len(get_parts(b))
        assert math.isclose((u-x)*(v-y)*count,gfa,abs_tol=1e-5)
        buildings.append([tag,kind,phase,x,y,u-x,v-y,h,count])
    name=next(iter(get_psets(b)))
    site=model.by_type('IfcSite')[0]
    group,properties=next(iter(get_psets(site).items()))
    key=next(k for k in properties if k!='id')
    return dict(buildings=buildings,properties=[name,*keys],
                site=[group,key,json.loads(properties[key])])


def evidence(data):
    payload=data['site'][2]
    buildings={k:box(x,y,x+w,y+d) for k,_,_,x,y,w,d,*_ in data['buildings']}
    lines={p['id']:p for p in payload['networks']}
    edges=payload['graph']['edges']
    gaps=[]
    segments={}
    intrusions=0
    missing_width=set()
    skipped=0
    for edge in edges:
        a,b=edge['u'],edge['v']
        if a not in buildings or b not in buildings or edge['via'] not in lines:
            skipped+=1
            continue
        line=lines[edge['via']]
        g=LineString(line['geom'])
        segments[edge['via']]=g
        gaps.extend(g.distance(buildings[k]) for k in (a,b))
        width=line.get('width_m')
        if not isinstance(width,(int,float)) or not math.isfinite(width) or width<=0:
            missing_width.add(edge['via'])
            continue
        strip=g.buffer(width/2,cap_style=3,join_style=2)
        intrusions+=sum(strip.intersection(v).area>1e-8 for k,v in buildings.items() if k not in (a,b))
    return dict(edges=len(edges),lines=len(segments),incidences=len(gaps),
                skipped_edges=skipped,lines_without_width=len(missing_width),
                reached=sum(g<=1e-3 for g in gaps),worst_m=round(max(gaps),5) if gaps else None,
                gaps_m=[round(v,5) for v in gaps],other_building_hits=None if missing_width else intrusions,
                length_m=round(sum(s.length for s in segments.values()),5),
                union_m=round(unary_union(list(segments.values())).length,5))


def width_limit(path,obstacles):
    """Maximum full square-buffer width for *this* axis-aligned path.

    Ignore the two served buildings. Contact is allowed. The expanded
    segment overlaps a box only after its radius exceeds both axis gaps.
    """
    if len(path)<2:
        raise ValueError('at least two points required')
    gap=math.inf
    for (x,y),(u,v) in zip(path,path[1:]):
        if (x!=u and y!=v) or not all(map(math.isfinite,(x,y,u,v))):
            raise ValueError('expected finite rectilinear path')
        for l,b,r,t in obstacles:
            dx=max(l-max(x,u),min(x,u)-r,0.)
            dy=max(b-max(y,v),min(y,v)-t,0.)
            gap=min(gap,max(dx,dy))
    return 2*gap


def sensitivity(data,widths=(0.25,0.5,1,2,4,8)):
    """Independent what-if branches, each on a fresh copy, no parcel or permissions."""
    boxes={k:(x,y,x+w,y+d) for k,_,_,x,y,w,d,*_ in data['buildings']}
    out=[]
    for w in widths:
        if not math.isfinite(w) or w<=0:
            raise ValueError('expected positive widths')
        d=deepcopy(data)
        payload=d['site'][2]
        wanted={n['id'] for n in payload['networks'] if power_line(n)}
        payload['networks']=[n for n in payload['networks'] if n['id'] in wanted]
        payload['graph']['edges']=[e for e in payload['graph']['edges'] if e['via'] in wanted]
        for line in payload['networks']:
            line['width_m']=w
        connect(d,[],None)
        lines={n['id']:n for n in payload['networks']}
        info=evidence(d)
        if (not info['incidences'] or info['reached']!=info['incidences']
                or info['skipped_edges'] or info['other_building_hits']):
            out.append(dict(width_m=w,verified=False))
            continue
        limit=math.inf
        turns=0
        pairs=[]
        for edge in payload['graph']['edges']:
            others=[r for k,r in boxes.items() if k not in (edge['u'],edge['v'])]
            points=lines[edge['via']]['geom']
            limit=min(limit,width_limit(points,others))
            turns+=metrics(points)[1]
            pairs.extend((LineString(points),box(*r)) for r in others)
        assert limit+1e-7>=w
        if math.isfinite(limit):
            # Independent polygon overlay on both sides of the predicted transition.
            def intersects(test_width):
                return any(g.buffer(test_width/2,cap_style=3,join_style=2).intersection(r).area>1e-10
                           for g,r in pairs)
            assert not intersects(limit-0.001)
            assert intersects(limit+0.001)
        out.append(dict(width_m=w,verified=True,reached=info['reached'],
                        turns=turns,length_m=info['length_m'],union_m=info['union_m'],
                        limit_m=round(limit,5) if math.isfinite(limit) else None))
    return out


def choose_at_equal_cost(options):
    """For independent cables, rank tested paths by material, turns, then spare space.

    Never infer a design width from this ranking. If common trenching is allowed
    its length must be priced independently, so the objective changes.
    """
    verified=[r for r in options if r['verified']]
    return min(verified,key=lambda r:(r['length_m'],r['turns'],
               -r['limit_m'] if r['limit_m'] is not None else -math.inf,
               r['width_m']),default=None)


def check(model):
    log=json_logger()
    validate(model,log)
    objs=model.by_type('IfcBuilding')+model.by_type('IfcBuildingStorey')
    placed=[p for p in objs if p.ObjectPlacement]
    error=max([abs(get_local_placement(s.ObjectPlacement)[2,3]-s.Elevation)
               for s in placed if s.is_a('IfcBuildingStorey')],default=None)
    return dict(objects=len(objs),explicit_frames=len(placed),max_level_error=error,
                schema_findings=len(log.statements))


def run(root):
    path=next(root.rglob('*.ifc'))
    base=ifcopenshell.open(path)
    proposal=parse(base)
    # In-memory counterfactual only. The export does not carry authoritative site constraints.
    routed=connect(deepcopy(proposal),[],None)
    after=ifcopenshell.file.from_string(ifc(routed))
    back=parse(after)
    assert proposal['buildings']==back['buildings']
    assert proposal['properties']==back['properties']
    assert len(proposal['site'][2]['graph']['edges'])==len(back['site'][2]['graph']['edges'])
    for old,new in zip(proposal['site'][2]['graph']['edges'],back['site'][2]['graph']['edges']):
        assert all(old[k]==new[k] for k in ('u','v','type'))
    assert evidence(back)['worst_m']<1e-3
    for snapshot in (proposal,back):
        s=connection_review(snapshot)
        ref=evidence(snapshot)
        assert s['contacts']==ref['reached'] and s['checked']==ref['incidences']
        assert s['max_gap_m']==ref['worst_m']
    assert check(after)['schema_findings']==0
    options=sensitivity(proposal)
    return dict(before=evidence(proposal),after=evidence(back),frames_before=check(base),frames_after=check(after),
                sensitivity=options,independent_cable_choice=choose_at_equal_cost(options))
