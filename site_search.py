"""Bounded layout search for rectangular parcels with a single utility supply.

A design option, never a statement of compliance. Work only from the supplied
program, public site survey, written planning limits and proposed road width.
Keep the model proposal if this restricted family of layouts is infeasible.
"""
from collections import defaultdict
import math
import re
from random import Random
from corridor import route, metrics, segment_gap, expand
from parcel import accommodates


def bounds(points):
    x,y=zip(*points)
    return min(x),min(y),max(x),max(y)


def gap(a,b):
    return math.hypot(max(0,a[0]-b[2],b[0]-a[2]),max(0,a[1]-b[3],b[1]-a[3]))


def center(b):
    return (b[0]+b[2])/2,(b[1]+b[3])/2


def limits(text):
    def number(pattern,default=0):
        matches=re.findall(pattern,text,re.I)
        return min(float(n) for n in matches) if matches else default
    heights=re.search(r'floor.to.floor height.{0,90}?between ([\d.]+) m and ([\d.]+) m',text,re.I)
    return dict(
        setback=number(r'set\s*back (?:not less than |of |at least )?([\d.]+) m'),
        hazard=number(r'Class H-1[^:\n]*:\s*([\d.]+) m to any occupied'),
        access=number(r'within ([\d.]+) m of a conforming access road'),
        cap=number(r'aggregate footprint[^.\n]*?exceed ([\d.]+) percent',100)/100,
        retention=number(r'(?:retention|basin)[^.\n]*?([\d.]+) percent of (?:the )?total impervious')/100,
        roof=number(r'(?:building or structure|structure|building) shall exceed ([\d.]+) m',math.inf),
        storey=tuple(map(float,heights.groups())) if heights else None,
        short=number(r'segment may be shorter than ([\d.]+) m'),
        noise=number(r'(?:exceed|above) ([\d.]+) dB',math.inf))


def ground(kind):
    return any(k in kind for k in ('retention','basin','berm'))


def hazard(kind):
    return 'generator' in kind or 'fuel_storage' in kind


def program_rows(program,proposal,capacity):
    """Distinguish cumulative phase counts when adding them breaches coverage."""
    if len({(p['type'],p['phase']) for p in program})!=len(program):
        return []
    specs=sorted(program,key=lambda s:s['phase'])
    total=sum(s['min_area_m2']*s.get('count',1) for s in specs if not ground(s['type']))
    used=defaultdict(int)
    offered=defaultdict(list)
    for row in proposal:
        offered[row[1],row[2]].append(row)
    result=[]
    for s in specs:
        kind,phase=s['type'],s['phase']
        count=s.get('count',1)
        if total>capacity and used[kind] and count>used[kind]:
            count-=used[kind]
        if not 1<=count<=12:return []
        used[kind]+=count
        for i in range(count):
            options=offered[kind,phase]
            ident=s['id'] if count==1 else s['id']+'_'+str(i+1)
            row=options[i] if i<len(options) else [ident,kind,phase,0,0,0,0,0,0]
            result.append((s,row))
    if sum(s['min_area_m2'] for s,_ in result if not ground(s['type']))>capacity:
        return []
    return result


def projections(s,row,c,area):
    """Footprints of several aspect ratios, rounded outward at 1 cm."""
    ratio=s.get('aspect_max',math.inf)
    if area<=0 or ratio<1:return
    ratios=[1,1.5,2,2/3,.5]
    if row[5]>0 and row[6]>0:ratios.append(row[5]/row[6])
    if ground(s['type']):ratios.extend([3,1/3,4,.25])
    for r in ratios:
        w=math.ceil(math.sqrt(area*r)*100)/100
        d=math.ceil(area/w*100)/100
        if max(w,d)/min(w,d)>ratio+1e-9:continue
        if ground(s['type']):
            h,n=max(0,row[7]),0
        else:
            n=max(1,math.ceil(s.get('min_gfa_m2',0)/(w*d)))
            h=min(row[7] or 4*n,c['roof'])
            if c['storey'] and n>1:
                lo,hi=c['storey']
                h=min(max(h,n*lo),n*hi,c['roof'])
                if h<n*lo:continue
        yield w,d,h,n


def place_options(s,row,area,c,site,blocks,lane):
    l,b,r,t=bounds(site['parcel'])
    mid=lane[0]+(lane[2]-lane[0])/2
    surface=ground(s['type'])
    pad=0 if surface else c['setback']
    l,b,r,t=l+pad,b+pad,r-pad,t-pad
    output=[]
    for w,d,h,n in projections(s,row,c,area):
        if w>r-l or d>t-b:continue
        xs=[lane[0]-w-1,lane[2]+1,l,r-w]
        if not surface:
            xs.extend([mid-c['access']*.8-w,mid+c['access']*.8])
        ys=[b,t-d,*[b+k*(t-b-d)/14 for k in range(1,14)]]
        for block in blocks:
            ys.extend((block[1]-d-.25,block[3]+.25))
            if surface:xs.extend((block[0]-w-.25,block[2]+.25))
        for x in sorted(set(xs)):
            if not l<=x<=r-w+1e-8:continue
            distance=max(0,mid-x-w,x-mid)
            if not surface and distance>c['access']:continue
            for y in sorted(set(ys)):
                if not b<=y<=t-d+1e-8:continue
                box=(x,y,x+w,y+d)
                if gap(box,lane)<.01 or any(gap(box,q)<.01 for q in blocks):continue
                if not accommodates(site['parcel'],expand(box,pad)):continue
                output.append((box,h,n))
    return output


def spine(site,width,blocks):
    """Longest unobstructed inward road from a surveyed horizontal frontage."""
    poly=site['parcel']
    l,b,r,t=bounds(poly)
    if len(poly)!=4 or set(map(tuple,poly))!={(x,y) for x in (l,r) for y in (b,t)}:return
    spans=[]
    for i in site['frontage_edge']:
        p,q=poly[i],poly[(i+1)%len(poly)]
        if p[1]!=q[1]:continue
        x=l+width/2
        for a,_,u,_ in sorted(blocks)+[(r,0,r,0)]:
            end=a-width/2
            if end>x:spans.append((end-x,(x+end)/2,p[1]))
            x=max(x,u+width/2)
    for _,x,y in sorted(spans,reverse=True)[:3]:
        yield (x-width/2,b,x+width/2,t),y


def screen(items,config,site):
    """Line of sight from mechanical equipment to receivers. No dB credit assumed."""
    missed=0
    peak=0
    for receiver in site.get('receptors',[]):
        p=receiver['point']
        energy=0.
        for i,(s,_,(box,h,_)) in enumerate(items):
            if 'sound_power_db' not in s and not hazard(s['type']):continue
            q=center(box)
            distance=max(1,math.dist(p,q))
            blocked=False
            for j,(other,_,(ob,oh,_)) in enumerate(items):
                if i==j or not oh or segment_gap(p,q,ob)>1e-7:continue
                frac=min(1,math.dist(p,center(ob))/distance)
                if oh>1.7+(h-1.7)*frac:
                    blocked=True
                    break
            if hazard(s['type']) and not blocked:missed+=1
            if 'sound_power_db' in s:
                energy+=10**(s['sound_power_db']/10)/(2*math.pi*distance**2)
        if energy:peak=max(peak,10*math.log10(energy))
    return missed,max(0,peak-config['noise'])


def sightlines(items,c,site):
    """Check both the first build and all later builds independently."""
    samples=[screen([item for item in items if item[0]['phase']<=p],c,site)
             for p in sorted({s['phase'] for s,_,_ in items})]
    return tuple(map(max,zip(*samples)))


def improve_berm(items,c,site,lane,blocks):
    """Move a proposed earth screen along blocked views, allowing side slopes."""
    berms=[i for i,(s,_,_) in enumerate(items) if 'berm' in s['type']]
    yards=[q for s,_,q in items if hazard(s['type'])]
    if len(berms)!=1 or not yards or not site.get('receptors'):return items
    i=berms[0]
    s,row,_=items[i]
    obstacles=blocks+[lane]+[q[0] for j,(_,_,q) in enumerate(items) if j!=i]
    score=sightlines(items,c,site)
    if not score[0]:return items
    best=items
    for yard,z,_ in yards:
        a,b=center(yard)
        height=min(c['roof'],max(1.8,z+.25))
        depth=max(4*height,math.sqrt(s['min_area_m2']))
        for receiver in site['receptors']:
            u,v=receiver['point']
            for f in (.15,.25,.35,.5,.65,.8):
                x,y=a+(u-a)*f,b+(v-b)*f
                for w,d in [(depth,depth),(depth*2,depth),(depth,depth*2)]:
                    box=x-w/2,y-d/2,x+w/2,y+d/2
                    if not accommodates(site['parcel'],box) or any(gap(box,k)<.5 for k in obstacles):continue
                    trial=items[:]
                    trial[i]=(s,row,(box,height,0))
                    new=sightlines(trial,c,site)
                    if new<score:
                        best,score=trial,new
                        if not score[0]:return best
    return best


def allocate(specs,options,c,site,source,rng):
    """Randomized restricted-candidate search. Earlier construction stays fixed."""
    if not all(options):return
    pool=[]
    for s,choices in zip(specs,options):
        pool.append([(p,math.dist(center(p[0]),source)) for p in choices])
    difficulties=[len(o) for o in pool]
    for attempt in range(720):
        order=sorted(range(len(pool)),key=lambda i:difficulties[i]*rng.uniform(.5,2))
        placed={}
        for i in order:
            s,row=specs[i]
            def penalty(item):
                (box,h,n),dist=item
                diff=0
                for j,(other,_,_) in placed.items():
                    kind=specs[j][0]['type']
                    guard=c['hazard'] if (hazard(kind)!=hazard(s['type'])
                           and not ground(kind) and not ground(s['type'])) else 1.
                    if gap(box,other)<guard:return math.inf
                if not ground(s['type']):
                    diff=dist*(1 if s['phase']==1 else .6)
                    if hazard(s['type']):
                        diff-=min((math.dist(center(box),r['point']) for r in site.get('receptors',[])),default=0)
                return diff+rng.random()*max(10,dist)
            samples=pool[i] if len(pool[i])<=70 else rng.sample(pool[i],70)
            value,index=min((penalty(item),idx) for idx,item in enumerate(samples))
            if not math.isfinite(value):break
            placed[i]=samples[index][0]
        else:
            yield [(*specs[i],placed[i]) for i in range(len(specs))]


def solve_radial(proposal,site,program,text,schema,objective):
    """Try full-length service spines and radial feeders for a single supply.

    Connections are inferred only for an explicit source/bus/load relationship
    in the requested data dialect. No tasks, saved solutions or grades are used.
    """
    entries=[p for p in site.get('utility_entries',[]) if p.get('kind')=='power']
    if len(entries)!=1 or not site.get('frontage_edge') or not 1<=len(program)<=16:return
    edge_types=schema['graph']['edges'][0]['type']
    types=schema['networks'][0]['type'].split(' | ')
    cables=[k for k in types if 'power' in k]
    link=re.search(r'(\w+)\s*\((?:the )?(\w+) to (?:a |an |each |the )?([\w ]+)\)',edge_types)
    inlet=re.search(r'(\w+)\s*\(interconnection to (?:the )?(\w+)\)',edge_types)
    if not link or not inlet or link[2]!=inlet[2] or len(cables)!=1 or 'road' not in types:return
    bus,load=link[2],link[3].strip().replace(' ','_')
    roads=[n for n in proposal['site'][2]['networks'] if n.get('type')=='road' and n.get('width_m',0)>0]
    if not roads:return
    width=max(road['width_m'] for road in roads)
    c=limits(text)
    if not c['access']:return
    point=tuple(entries[0]['point'])
    l,b,r,t=bounds(site['parcel'])
    capacity=(r-l)*(t-b)*c['cap']
    specs=program_rows(program,proposal['buildings'],capacity)
    if not 1<=len(specs)<=16 or len({row[0] for _,row in specs})!=len(specs):return
    sources=[i for i,(s,_) in enumerate(specs) if s['type']==bus]
    targets=[i for i,(s,_) in enumerate(specs) if s['type']==load]
    if len(sources)!=1 or not targets:return
    source=sources[0]
    phase=min(s['phase'] for s,_ in specs)
    if specs[source][0]['phase']!=phase:return
    obstacles=[expand(bounds(e['polygon']),e.get('buffer_m',0)) for e in site.get('exclusions',[])]
    roof=sum(s['min_area_m2'] for s,_ in specs if not ground(s['type']))
    areas=[s['min_area_m2'] for s,_ in specs]
    for i,(s,_) in enumerate(specs):
        if 'retention' in s['type'] or 'basin' in s['type']:
            areas[i]=max(areas[i],c['retention']*(roof*1.01+width*(t-b)))
    rng=Random(0)
    candidates=[]
    early=re.search(r'Phase 1 utility quantities.{0,200}?shall not exceed ([\d.]+)\b',text,re.I)
    north_later=re.search(r'(?:second|later)[^.\n]{0,80}northern[^.\n]{0,60}Phase 2',text,re.I)
    for lane,y in spine(site,width,obstacles):
        options=[place_options(s,row,a,c,site,obstacles,lane) for (s,row),a in zip(specs,areas)]
        for items in allocate(specs,options,c,site,point,rng):
            boxes=[p[0] for _,_,p in items]
            if north_later and any(items[i][0]['phase']==2 and center(boxes[i])[1]<(b+t)/2 for i in targets):continue
            if sum((q[2]-q[0])*(q[3]-q[1]) for q,(s,_,_) in zip(boxes,items)
                   if not ground(s['type']))>capacity:continue
            miss,noise=sightlines(items,c,site)
            feed=gap(boxes[source],point+point)
            lengths=[gap(boxes[source],boxes[i]) for i in targets]
            access=max(abs(center(q)[1]-y) for q in boxes)*objective.get('weights',{}).get('road_length',1)
            early_cost=feed+access+sum(a for a,i in zip(lengths,targets) if items[i][0]['phase']==phase)
            excess=max(0,early_cost-float(early[1])) if early else 0
            distance=feed+access+sum(lengths)+early_cost*.5+excess*3
            candidates.append(((distance+miss*30+noise*12,miss,noise),items,lane,y))
    best=None
    weights=objective.get('weights',{})
    street_weight=weights.get('road_length',1)
    cost_limits=[float(n) for n in re.findall(r'roadway length[^.\n]*?shall not exceed ([\d.]+)\b',text,re.I)]
    shortlist=sorted(candidates,key=lambda option:option[0])[:42]
    selected={id(p) for p in shortlist}
    quiet=sorted(candidates,key=lambda p:(p[0][1],p[0][2],p[0][0]))
    shortlist.extend(p for p in quiet[:42] if id(p) not in selected)
    for _,items,lane,y in shortlist:
        x=center(lane)[0]
        items=improve_berm(items,c,site,lane,obstacles)
        miss,noise=sightlines(items,c,site)
        boxes=[p[0] for _,_,p in items]+[point+point]
        ids=[row[0] for _,row,_ in items]+[entries[0].get('id','UTILITY')]
        if len(set(ids))!=len(ids):continue
        end=max((center(q)[1] for q,(s,_,_) in zip(boxes,items)
                 if not ground(s['type'])),key=lambda z:abs(z-y))
        road=abs(end-y)
        lines=[dict(id='Access',type='road',width_m=width,phase=phase,geom=[[x,y],[x,end]])]
        edges=[]
        lengths=defaultdict(float)
        lengths[phase]=street_weight*road
        for a,b_,kind in [(-1,source,inlet[1])]+[(source,i,link[1]) for i in targets]:
            blocks=obstacles+[q for j,q in enumerate(boxes[:-1]) if j not in (a,b_)]
            path=route(boxes[a],boxes[b_],blocks,0,site['parcel'],bend_cost=c['short'])
            if not path or any(math.dist(p,q)<c['short'] for p,q in zip(path,path[1:])):break
            key='Feed'+str(len(lines))
            when=items[b_][0]['phase']
            lengths[when]+=metrics(path)[0]*weights.get('mv_cable_length',1)
            edges.append(dict(u=ids[a],v=ids[b_],type=kind,via=key))
            lines.append(dict(id=key,phase=when,type=cables[0],geom=list(map(list,path))))
        else:
            total=sum(lengths.values())
            excess=max(0,total-cost_limits[0]) if cost_limits else 0
            if early:excess+=max(0,lengths[phase]-float(early[1]))
            score=(excess>0,miss,excess,total+15*noise)
            if best and score>=best[0]:continue
            rows=[]
            for s,row,(q,h,n) in items:
                rows.append([row[0],s['type'],s['phase'],*q[:2],q[2]-q[0],q[3]-q[1],h,n])
            network=dict(networks=lines,graph=dict(nodes=ids,edges=edges))
            best=score,dict(proposal,buildings=rows,site=[*proposal['site'][:2],network])
    return best[1] if best else None
