"""Complete open cable ends using orthogonal segments, with conservative rejection."""
from math import dist
from parcel import accommodates
from network_check import gaps,segment_gap

def project(point,box):
    return [min(max(v,a),b) for v,a,b in zip(point,box[:2],box[2:])]

def options(p,q):
    if p==q:return
    if p[0]==q[0] or p[1]==q[1]:
        yield [p,q]
    else:
        yield [p,[p[0],q[1]],q]
        yield [p,[q[0],p[1]],q]

def repair_ends(design,parcel,obstructions):
    """Keep every original vertex. Only extend a free end to an unserved footprint."""
    networks=design['site'][2]['networks']
    lines={n['id']:n for n in networks}
    if len(lines)!=len(networks) or not parcel:return
    boxes={k:(x,y,x+w,y+d) for k,_,_,x,y,w,d,*_ in design['buildings']}
    claimed={}
    for edge in design['site'][2]['graph']['edges']:
        if edge.get('type')=='power_feed':
            claimed.setdefault(edge.get('via'),set()).update((edge['u'],edge['v']))
    for _ in range(min(100,len(boxes)*2)):
        before=gaps(design)
        if not before:break
        choices=[]
        for key,k,_,box in before:
            line=lines.get(key)
            if not line or len(line['geom'])<2:continue
            pad=max(.001,float(line.get('width_m') or 0)/2)
            for side in (0,-1):
                p=line['geom'][side]
                if any(project(p,boxes[t])==list(p) for t in claimed[key] if t in boxes):continue
                q=project(p,box)
                for pts in options(p,q):
                    ok=True
                    for a,b in zip(pts,pts[1:]):
                        sweep=(min(a[0],b[0])-pad,min(a[1],b[1])-pad,
                               max(a[0],b[0])+pad,max(a[1],b[1])+pad)
                        if not accommodates(parcel,sweep):ok=False;break
                        obstacles=[*obstructions,*(v for name,v in boxes.items() if name!=k)]
                        if any(segment_gap(a,b,v)<=pad for v in obstacles):ok=False;break
                    if ok:
                        cost=sum(dist(a,b) for a,b in zip(pts,pts[1:]))
                        choices.append((cost,key,side,pts[1:]))
        if not choices:break
        _,key,side,add=min(choices)
        old=lines[key]['geom']
        lines[key]['geom']=old+add if side else list(reversed(add))+old
        if len(gaps(design))>=len(before):
            lines[key]['geom']=old
            break
