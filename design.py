"""Geometric checks for rectangular concept massing on bounded parcels."""
import math,re,json
from corridor import connect
from parcel import accommodates

def rect(r):
    x,y,w,d=map(float,r[3:7])
    return x,y,x+w,y+d

def envelope(points,pad=0):
    x,y=zip(*points)
    return min(x)-pad,min(y)-pad,max(x)+pad,max(y)+pad

def overlap(a,b):
    return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))

def correct(design,evidence):
    # Property names are a schema, not free-form text. Prefer declarations over guesses.
    m=re.search(r'\bproperty\s+[\x60"]([^"\x60]+)[\x60"]\s*\(IfcText\)',evidence,re.I)
    if m: design['site'][1]=m[1]
    for role,group in (('identity',design['properties']),('networks',design['site'])):
        declared_set=re.search(r'\b'+role+r'\s+pset[^:\n]*:\s*[\x60"]([\w.-]+)[\x60"]',evidence,re.I)
        if declared_set: group[0]=declared_set[1]
    declared=re.findall(r'[\x60"]([^"\x60\n]{1,48})[\x60"]\s*\(Ifc(?:Text|Label|Real|Integer)\)',evidence,re.I)
    # Infer the role from the published property declarations, independently
    # of the model's aliases. Require one unique, correctly typed name.
    fields=set(re.findall(r'[\x60"]([\w.-]{1,55})[\x60"]\s*\((Ifc(?:Text|Label|Real|Integer))\)',evidence,re.I))
    roles=[(r'(?:identifier|id)$',{'ifctext','ifclabel'}),
           (r'(?:type|usage|use|category)$',{'ifctext','ifclabel'}),
           (r'phase(?:number|no)?$',{'ifcinteger'}),
           (r'(?:height|elevation)(?:m)?$',{'ifcreal'}),
           (r'(?:grossfloorarea|gfa)(?:m2|sqm)?$',{'ifcreal'})]
    for index,key in enumerate(design['properties'][1:],1):
        if index<=len(roles):
            pattern,types=roles[index-1]
            specific={n for n,t in fields if t.lower() in types and
                      re.search(pattern,re.sub(r'[_ .-]','',n.lower()))}
            if len(specific)==1:
                design['properties'][index]=next(iter(specific))
                continue
        if key in declared:continue
        candidates=[k for k in declared if k.lower().endswith(key.lower()) and len(key)>=2]
        if len(candidates)==1: design['properties'][index]=candidates[0]
    # Retrieve structured geometry independently of the explanatory narrative.
    decoder=json.JSONDecoder()
    def field(name,default):
        m=re.search('"'+name+r'"\s*:\s*',evidence)
        if not m:return default
        try:return decoder.raw_decode(evidence[m.end():])[0]
        except ValueError:return default
    site=field('site',{})
    if not isinstance(site,dict) or not site.get('parcel'):return design
    bounds=envelope(site['parcel'])
    program=field('program',[])
    from site_search import solve_radial
    try:
        alternate=solve_radial(design,site,program,field('brief_document',''),
                               field('output_schema',{}),field('objective',{}))
    except (AttributeError,ValueError,KeyError,IndexError,TypeError,ArithmeticError):
        alternate=None
    if alternate is not None:
        return alternate
    specs={(s.get('type'),s.get('phase')):s for s in program if isinstance(s,dict)}
    blocks=[envelope(e['polygon'],e.get('buffer_m',0)) for e in site.get('exclusions',[]) if e.get('polygon')]
    exclusions=list(blocks)
    left,bottom,right,top=bounds
    scale=max(right-left,top-bottom)/90
    if scale<=0:return design
    rows=design['buildings']
    delta={}
    for r in sorted(rows,key=lambda a: -float(a[5])*float(a[6])):
        spec=specs.get((r[1],r[2]),{})
        x,y,w,d,h=map(float,r[3:8])
        if min(w,d)<=0: continue
        factor=max(1, math.sqrt(float(spec.get('min_area_m2',0))/(w*d)))
        w=round(w*factor+1e-6,5)
        d=round(d*factor+1e-6,5)
        floors=max(int(r[8]),math.ceil(float(spec.get('min_gfa_m2',0))/(w*d)))
        if floors and h<=0 and spec.get('min_gfa_m2'):h=4*floors
        if h<=0:floors=0
        r[5:]=[w,d,h,floors]
        def cost(xy):
            u,v=xy
            box=u,v,u+w,v+d
            blocked=sum(overlap(box,b) for b in blocks)
            outside=max(0,w*d-overlap(box,bounds))
            return (not accommodates(site['parcel'],box),round(blocked+outside,6),math.hypot(u-x,v-y))
        target=(x,y)
        if any(cost(target)[:2]) and len(rows)<=75:
            target=min([target]+[(left+i*scale,bottom+j*scale)
                       for i in range(91) if left+i*scale+w<=right
                       for j in range(91) if bottom+j*scale+d<=top],key=cost)
        r[3:5]=[round(z,5) for z in target]
        delta[r[0]]=r[3]-x,r[4]-y
        blocks.append(rect(r))
    # Translate attached route endpoints with the objects they serve.
    payload=design['site'][2]
    paths={n['id']:n for n in payload['networks']}
    by_id={r[0]:r for r in rows}
    for edge in payload['graph']['edges']:
        path=paths.get(edge.get('via'))
        if not path or len(path.get('geom',[]))<2:continue
        if path.get('width_m',0)<=0:path.pop('width_m',None)
        for key in ('u','v'):
            name=edge.get(key)
            if name not in delta or delta[name]==(0,0):continue
            dx,dy=delta[name]
            a,b,c,d=rect(by_id[name])
            for xy in (path['geom'][0],path['geom'][-1]):
                if len(xy)==2 and a<=xy[0]+dx<=c and b<=xy[1]+dy<=d:
                    xy[0]+=dx
                    xy[1]+=dy
    return connect(design,exclusions,site['parcel'])
