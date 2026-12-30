"""Plan-view screening. All lengths use the same coordinate system as the layout."""
from collections import defaultdict
from heapq import heappush, heappop
from math import isfinite, hypot
from parcel import accommodates


def expand(box, p):
    x, y, r, t = box
    return x-p, y-p, r+p, t+p


def sides(box):
    x, y, r, t = box
    return [(x,(y+t)/2), (r,(y+t)/2), ((x+r)/2,y), ((x+r)/2,t)]


def metrics(path):
    length = sum(abs(x-u)+abs(y-v) for (x,y),(u,v) in zip(path,path[1:]))
    return length, max(0,len(path)-2)


def route(source, target, obstacles, radius, boundary=None, bend_cost=0):
    """Sparse coordinate grid. Terminals use side midpoints. Touching is allowed.

    A nonnegative bend cost in equivalent length trades distance for fewer turns.
    Obstacles use a square buffer. Midpoints are candidate ports, not equipment pins.
    """
    if not isfinite(radius) or radius < 0 or not isfinite(bend_cost) or bend_cost < 0:
        raise ValueError("invalid routing parameter")
    def point(b):
        return b[:2]==b[2:]
    if any(not all(map(isfinite,b)) or ((b[0]>=b[2] or b[1]>=b[3])
           and (i>=2 or not point(b))) for i,b in enumerate([source,target,*obstacles])):
        raise ValueError("invalid footprint")
    if len(obstacles)>36 or (boundary and len(boundary)>100):
        return None
    blocks=[b for b in (source,target) if not point(b)]+[expand(o,radius) for o in obstacles]
    start, goals = sides(source), set(sides(target))
    axes=[]
    for i in (0,1):
        ticks={p[i] for p in start+list(goals)}
        for b in blocks:
            ticks.update([b[i], b[i+2]])
        for p in boundary or ():
            ticks.update([p[i]-radius,p[i]+radius])
        axes.append(sorted(ticks))
    if len(axes[0])*len(axes[1])>12000:
        return None
    def clear(a,b):
        x, y = min(a[0],b[0]), min(a[1],b[1])
        u, v = max(a[0],b[0]), max(a[1],b[1])
        if any(x<r and u>l and y<t and v>s for l,s,r,t in blocks):
            return False
        if boundary:
            # A surveyed point may be on the exact property line. A centreline
            # may reach it, while a declared positive buffer must fit in full.
            if radius==0:
                eps=1e-7
                if u==x: x,u=x-eps,u+eps
                if v==y: y,v=y-eps,v+eps
                return accommodates(boundary,(x,y,u,v))
            return accommodates(boundary,expand((x,y,u,v),radius))
        return True

    queue, best, prev = [], {}, {}
    def offer(node, raw, turns, parent):
        score=(raw+bend_cost*turns, turns, raw)
        if node not in best or score<best[node]:
            best[node],prev[node]=score,parent
            heappush(queue,(score,node))
    for x,y in start:
        offer((axes[0].index(x),axes[1].index(y),2),0,0,None)
    while queue:
        score,node=heappop(queue)
        if score!=best[node]:
            continue
        i,j,heading=node
        pt=axes[0][i],axes[1][j]
        if pt in goals and heading!=2:
            path=[]
            while node is not None:
                i,j,_=node
                p=axes[0][i],axes[1][j]
                if len(path)>=2 and any(path[-2][k]==path[-1][k]==p[k] for k in (0,1)):
                    path.pop()
                path.append(p)
                node=prev[node]
            return list(reversed(path))
        for a,b,d in ((i-1,j,0),(i+1,j,0),(i,j-1,1),(i,j+1,1)):
            if 0<=a<len(axes[0]) and 0<=b<len(axes[1]):
                q=axes[0][a],axes[1][b]
                if clear(pt,q):
                    offer((a,b,d),score[2]+abs(pt[d]-q[d]),
                          score[1]+int(heading not in (2,d)),node)
    return None


def power_line(line):
    return any(k in str(line.get('type','')).lower() for k in ('electric','power','cable','feeder'))


def segment_gap(a,b,box):
    """Euclidean segment-to-rectangle gap, including crossings and point segments."""
    x,y=a
    u,v=b
    l,s,r,t=box
    if not all(map(isfinite,(x,y,u,v,l,s,r,t))) or l>=r or s>=t:
        raise ValueError('invalid segment or footprint')
    dx,dy=u-x,v-y
    lo,hi=0.,1.
    for p,d,low,high in ((x,dx,l,r),(y,dy,s,t)):
        if d:
            i,j=(low-p)/d,(high-p)/d
            lo,hi=max(lo,min(i,j)),min(hi,max(i,j))
        elif not low<=p<=high:
            break
    else:
        if lo<=hi:
            return 0.
    # A disjoint closest pair involves a segment endpoint or a rectangle corner.
    gap=min(hypot(max(l-i,0.,i-r),max(s-j,0.,j-t)) for i,j in (a,b))
    length2=dx*dx+dy*dy
    if length2:
        for i,j in ((l,s),(l,t),(r,s),(r,t)):
            h=min(1.,max(0.,((i-x)*dx+(j-y)*dy)/length2))
            gap=min(gap,hypot(x+h*dx-i,y+h*dy-j))
    return gap


def connection_review(data):
    """Screen endpoint incidences even if a strip cannot be sized. No mutation."""
    payload=data['site'][2]
    boxes={n:(x,y,x+w,y+d) for n,_,_,x,y,w,d,*_ in data['buildings']}
    lines={n['id']:n for n in payload['networks']}
    if len(lines)!=len(payload['networks']) or len(boxes)!=len(data['buildings']):
        raise ValueError('ambiguous layout identity')
    missing=sum(power_line(n) and (not n.get('width_m') or not isfinite(n['width_m'])
                or n['width_m']<=0) for n in lines.values())
    skipped=0
    gaps=[]
    for e in payload['graph']['edges']:
        line=lines.get(e['via'])
        points=line.get('geom',[]) if line else []
        if len(points)<2 or any(e[k] not in boxes for k in ('u','v')):
            skipped+=1
            continue
        for k in ('u','v'):
            gaps.append(min(segment_gap(a,b,boxes[e[k]]) for a,b in zip(points,points[1:])))
    return dict(contacts=sum(g<=0.001 for g in gaps),checked=len(gaps),
                max_gap_m=round(max(gaps),5) if gaps else None,
                unknown_cable_widths=missing,unmeasured_edges=skipped)


def connect(data, exclusions, boundary):
    """Replace a cable geometry only when every associated edge can be routed."""
    payload=data['site'][2]
    boxes={n:(x,y,x+w,y+d) for n,_,_,x,y,w,d,*_ in data['buildings']}
    lines=payload['networks']
    ids={r['id'] for r in lines}
    if len(ids)!=len(lines) or len(boxes)!=len(data['buildings']):
        raise ValueError("ambiguous layout identity")
    groups=defaultdict(list)
    for edge in payload['graph']['edges']:
        groups[edge.get('via')].append(edge)
    budget=24
    for line in list(lines):
        if not power_line(line):
            continue
        edges=groups[line['id']]
        if not 0<len(edges)<=budget:
            continue
        radius=float(line.get('width_m') or 0)/2
        if radius<=0:
            continue
        budget-=len(edges)
        fresh=[]
        for idx,edge in enumerate(edges):
            a,b=edge['u'],edge['v']
            if a==b or a not in boxes or b not in boxes:
                break
            obs=exclusions+[box for key,box in boxes.items() if key not in (a,b)]
            path=route(boxes[a],boxes[b],obs,radius,boundary)
            key=line['id'] if not idx else f"{line['id']}_{idx+1}"
            if not path or (idx and key in ids):
                break
            fresh.append(dict(line,id=key,geom=[list(p) for p in path]))
        if len(fresh)!=len(edges):
            continue
        lines[lines.index(line)]=fresh[0]
        lines.extend(fresh[1:])
        for edge,replacement in zip(edges,fresh):
            edge['via']=replacement['id']
            ids.add(replacement['id'])
    return data
