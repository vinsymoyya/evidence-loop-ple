"""Measure the distance from a physical service path to each declared building."""
from math import hypot,inf

def segment_gap(a,b,box):
    x,y=a
    dx,dy=b[0]-x,b[1]-y
    l,s,r,n=box
    def point_gap(u,v):
        return hypot(max(l-u,0,u-r),max(s-v,0,v-n))
    candidates=[point_gap(*a),point_gap(*b)]
    # If a segment crosses a side, the footprint gap is zero.
    for t in [*(([(l-x)/dx,(r-x)/dx]) if dx else []),*(([(s-y)/dy,(n-y)/dy]) if dy else [])]:
        if 0<t<1:candidates.append(point_gap(x+dx*t,y+dy*t))
    denom=dx*dx+dy*dy
    if denom:
        for u in [l,r]:
            for v in [s,n]:
                t=max(0,min(1,((u-x)*dx+(v-y)*dy)/denom))
                candidates.append(hypot(u-x-dx*t,v-y-dy*t))
    return min(candidates)

def gaps(design):
    payload=design['site'][2]
    lines={line['id']:line['geom'] for line in payload['networks']}
    boxes={k:(x,y,x+w,y+d) for k,_,_,x,y,w,d,*_ in design['buildings']}
    failed=[]
    for edge in payload['graph']['edges']:
        if edge.get('type')!='power_feed':continue
        route=lines.get(edge.get('via'),[])
        for k in (edge['u'],edge['v']):
            if k not in boxes:continue
            box=boxes[k]
            gap=min((segment_gap(a,b,box) for a,b in zip(route,route[1:])),default=inf)
            if gap>.001:
                failed.append((edge.get('via'),k,round(gap,3),box))
    return failed
