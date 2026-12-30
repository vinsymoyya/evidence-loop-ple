"""Format writers. The model supplies design decisions, coordinates and identifiers."""
import json
import math
import uuid
import io
import re
from xml.sax.saxutils import escape
from zipfile import ZipFile, ZIP_DEFLATED

IFC_REQUEST="""Design the proposed layout from the project inputs. You choose the geometry, dimensions
and connections. Do not confuse the sample with the requested design. Return strictly the JSON requested.
One entry per building including ancillary and landscape program items. Use unique IDs. Enforce area, quantity,
floor area, separation, setback, phase and exclusion requirements. Coordinates x,y are the lower-left
corner in metres. Width extends along X and depth along Y. For gross floor area uses include actual storeys.
Use zero height and zero storeys for below-grade ground works. The property names and set names MUST equal
the exact names specified in the IFC contract. Specify real routes using polylines with coordinate pairs. Include the requested network and graph data
using the exact field names and values from the project output schema. Provide via references to the correct
network identifiers. Check each line reaches the footprints it serves. For each cable look for a
supported full corridor width in metres. Do not infer corridor width from a conductor diameter
or a sample route. For absent numeric properties use 0. Include every program object. Never use generic
'id' or 'use' if different property-set keys are specified in the documents."""

def design_format():
    def record(fields):
        return dict(type="object",properties=fields,required=list(fields),additionalProperties=False)
    def array(element):
        return dict(type="array",items=element)
    def typed(spec):
        return {k:dict(type=v) for v,keys in spec.items() for k in keys.split()}
    building=record(typed({"string":"id use","integer":"phase storeys","number":"x y width depth height"}))
    line=record({**typed({"string":"id type","integer":"phase","number":"width_m"}),
                 "geom":array(array({"type":"number"}))})
    edge=record(typed({"string":"u v type via"}))
    graph=record({"nodes":array({"type":"string"}),"edges":array(edge)})
    schema=record({"buildings":array(building),"networks":array(line),"graph":graph,
                   **typed({"string":"building_pset id_key type_key phase_key height_key area_key site_pset site_key"})})
    return dict(type="json_schema",json_schema=dict(name="building_design",strict=True,schema=schema))

def normalize(design):
    rows=[[item[k] for k in "id use phase x y width depth height storeys".split()]
          for item in design["buildings"]]
    props=[design[k] for k in "building_pset id_key type_key phase_key height_key area_key".split()]
    return dict(buildings=rows,properties=props,site=[design["site_pset"],design["site_key"],dict(networks=design['networks'], graph=design['graph'])])

def quote(s):
    return "'" + str(s).replace("'", "''") + "'"

def real(x):
    x = float(x)
    if not math.isfinite(x):
        raise ValueError("Nonfinite dimension")
    return f"{x:.8f}".rstrip("0")

def guid():
    alphabet = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_$"
    n = uuid.uuid4().int
    return quote("".join(alphabet[(n >> (6*i)) & 63] for i in range(21,-1,-1)))

def ifc(data):
    entities = []
    def add(text):
        key = f"#{len(entities)+1}"
        entities.append(key+"="+text+";")
        return key
    def group(parent, children):
        if children:
            add(f"IFCRELAGGREGATES({guid()},$,$,$,{parent},({','.join(children)}))")
    def props(owner,name,values):
        entries = []
        for key,value in values:
            if not key: continue
            if type(value) is int: typed = f"IFCINTEGER({value})"
            elif type(value) is float: typed = f"IFCREAL({real(value)})"
            elif isinstance(value,dict): typed = 'IFCTEXT('+quote(json.dumps(value,separators=(',',':')))+')'
            else: typed = 'IFCLABEL('+quote(value)+')'
            entries.append(add(f"IFCPROPERTYSINGLEVALUE({quote(key)},$,{typed},$)"))
        if entries:
            ps = add(f"IFCPROPERTYSET({guid()},$,{quote(name)},$,({','.join(entries)}))")
            add(f"IFCRELDEFINESBYPROPERTIES({guid()},$,$,$,({owner}),{ps})")
    zdir=add("IFCDIRECTION((0.,0.,1.))")
    xdir=add("IFCDIRECTION((1.,0.,0.))")
    def place(z):
        p=add(f"IFCCARTESIANPOINT((0.,0.,{real(z)}))")
        return add(f"IFCAXIS2PLACEMENT3D({p},{zdir},{xdir})")
    origin=place(0)
    context=add(f"IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.0E-05,{origin},$)")
    body=add(f"IFCGEOMETRICREPRESENTATIONSUBCONTEXT('Body','Model',*,*,*,*,{context},$,.MODEL_VIEW.,$)")
    units=[add(f"IFCSIUNIT(*,.{t}UNIT.,$,.{u}.)") for t,u in
           [('LENGTH','METRE'),('AREA','SQUARE_METRE'),('VOLUME','CUBIC_METRE')]]
    unit=add(f"IFCUNITASSIGNMENT(({','.join(units)}))")
    project=add(f"IFCPROJECT({guid()},$,'Design',$,$,$,$,({context}),{unit})")
    site_frame=add(f"IFCLOCALPLACEMENT($,{origin})")
    site=add(f"IFCSITE({guid()},$,'Site',$,$,{site_frame},$,$,.ELEMENT.,$,$,$,$,$)")
    group(project,[site])
    name,*keys=data['properties']
    buildings=[]
    identifiers=set()
    for label,kind,phase,x,y,w,d,h,count in data['buildings']:
        x,y,w,d,h=map(float,(x,y,w,d,h))
        count=int(count)
        if label in identifiers or min(w,d)<=0 or h<0 or not 0<=count<=200:
            raise ValueError("Invalid building dimensions, id or floor count")
        identifiers.add(label)
        points=[add(f"IFCCARTESIANPOINT(({real(a)},{real(b)}))") for a,b in
                [(x,y),(x+w,y),(x+w,y+d),(x,y+d)]]
        curve=add(f"IFCPOLYLINE(({','.join(points+[points[0]])}))")
        profile=add(f"IFCARBITRARYCLOSEDPROFILEDEF(.AREA.,$,{curve})")
        axis=origin if h else place(-.3)
        solid=add(f"IFCEXTRUDEDAREASOLID({profile},{axis},{zdir},{real(h or .3)})")
        shape=add(f"IFCSHAPEREPRESENTATION({body},'Body','SweptSolid',({solid}))")
        product=add(f"IFCPRODUCTDEFINITIONSHAPE($,$,({shape}))")
        frame=add(f"IFCLOCALPLACEMENT({site_frame},{origin})")
        obj=add(f"IFCBUILDING({guid()},$,{quote(label)},$,$,{frame},{product},$,.ELEMENT.,$,$,$)")
        buildings.append(obj)
        floors=[]
        for i in range(count if h else 0):
            elevation=i*h/count
            level=add(f"IFCLOCALPLACEMENT({frame},{place(elevation)})")
            floors.append(add(f"IFCBUILDINGSTOREY({guid()},$,{quote(str(label)+'_'+str(i+1))},$,$,{level},$,$,.ELEMENT.,{real(elevation)})"))
        group(obj,floors)
        props(obj,name,zip(keys,[str(label),kind,int(phase),h,w*d*count]))
    if not buildings: raise ValueError("No physical objects")
    group(site,buildings)
    if data.get("site"):
        pset,key,payload=data["site"]
        props(site,pset,[(key,payload)])
    return ("ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('ViewDefinition [CoordinationView]'),'2;1');\n"
            "FILE_NAME('model.ifc','2026-01-01T00:00:00',('Design'),('Engineering'),'STEP','IFC4','');\n"
            "FILE_SCHEMA(('IFC4'));\nENDSEC;\nDATA;\n"+'\n'.join(entities)+"\nENDSEC;\nEND-ISO-10303-21;\n")

def docx(text):
    buf=io.BytesIO()
    text=re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '',text)
    ns='http://schemas.openxmlformats.org/'
    def paragraph(line):
        heading=line.startswith('#')
        line=line.strip('# ').replace('**','')
        fmt='<w:b/><w:sz w:val="29"/><w:color w:val="164964"/>' if heading else '<w:sz w:val="22"/>'
        return ('<w:p><w:pPr><w:spacing w:after="120"/></w:pPr><w:r><w:rPr>'+fmt+
                '</w:rPr><w:t xml:space="preserve">'+escape(line)+'</w:t></w:r></w:p>')
    with ZipFile(buf,'w',ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml',f'<Types xmlns="{ns}package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>')
        z.writestr('_rels/.rels',f'<Relationships xmlns="{ns}package/2006/relationships"><Relationship Id="rId1" Type="{ns}officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>')
        z.writestr('word/document.xml',f'<w:document xmlns:w="{ns}wordprocessingml/2006/main"><w:body>'+
                   ''.join(paragraph(x) for x in text.splitlines() if x.strip())+'</w:body></w:document>')
    return buf.getvalue()
