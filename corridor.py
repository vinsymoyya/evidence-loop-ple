"""Plan-view screening. All lengths use the same coordinate system as the layout."""
from collections import defaultdict
from heapq import heappush, heappop
from math import isfinite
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
    if any(not all(map(isfinite,b)) or b[0]>=b[2] or b[1]>=b[3]
           for b in [source,target,*obstacles]):
        raise ValueError("invalid footprint")
    if len(obstacles)>36 or (boundary and len(boundary)>100):
        return None
    blocks=[source,target]+[expand(o,radius) for o in obstacles]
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
            return accommodates(boundary,expand((x,y,u,v),max(radius,1e-7)))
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
        if not any(k in str(line.get('type','')).lower() for k in ('electric','power','cable','feeder')):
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
