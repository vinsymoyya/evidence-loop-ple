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
from corridor import connect, metrics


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
    for edge in edges:
        a,b=edge['u'],edge['v']
        line=lines[edge['via']]
        g=LineString(line['geom'])
        segments[edge['via']]=g
        gaps.extend(g.distance(buildings[k]) for k in (a,b))
        strip=g.buffer(line['width_m']/2,cap_style=3,join_style=2)
        intrusions+=sum(strip.intersection(v).area>1e-8 for k,v in buildings.items() if k not in (a,b))
    return dict(edges=len(edges),lines=len(segments),incidences=len(gaps),
                reached=sum(g<=1e-3 for g in gaps),worst_m=round(max(gaps),5),
                gaps_m=[round(v,5) for v in gaps],other_building_hits=intrusions,
                length_m=round(sum(s.length for s in segments.values()),5),
                union_m=round(unary_union(list(segments.values())).length,5))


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
    assert check(after)['schema_findings']==0
    return dict(before=evidence(proposal),after=evidence(back),frames_before=check(base),frames_after=check(after))
