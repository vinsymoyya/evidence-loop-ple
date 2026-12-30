"""Read project evidence inside the isolated task container."""
from pathlib import Path
import os, re, json, sys, subprocess, shutil, itertools
from xml.etree import ElementTree
from zipfile import ZipFile

"""DXF model-space plan extraction. Drawing units only, not circuit lengths."""
from pathlib import Path
from collections import defaultdict,Counter
import math,json

def measure(p):
    if p.stat().st_size>25000000:return {}
    lines=p.read_bytes().decode('utf8',errors='replace').splitlines()
    pairs=list(zip((x.strip() for x in lines[::2]),lines[1::2]))
    paths=[]
    texts=[]
    errors=Counter()
    unit='unspecified'
    kind=''
    fields=defaultdict(list)
    bulges=[]
    entity=False
    def record():
        if not entity or fields.get('67',['0'])[0].strip()=='1':return
        layer=fields.get('8',['0'])[0]
        if kind in ('TEXT','MTEXT','ATTRIB'):
            texts.append((layer,float(fields['10'][0]),float(fields['20'][0]),''.join(fields['3']+fields['1'])[:220]))
        if kind not in ('LINE','LWPOLYLINE'):return
        if kind=='LINE':
            pts=[(float(fields[x][0]),float(fields[y][0])) for x,y in [('10','20'),('11','21')]]
        else:
            pts=list(zip(map(float,fields['10']),map(float,fields['20'])))
            if int(fields.get('70',['0'])[0])&1: pts.append(pts[0])
            if len(fields['10'])!=len(fields['20']) or len(bulges)!=len(fields['10']):
                raise ValueError('incomplete polyline')
        if len(pts)<2:return
        length=0
        for i,(a,b) in enumerate(zip(pts,pts[1:])):
            chord=math.dist(a,b)
            z=abs(float(bulges[i])) if kind=='LWPOLYLINE' else 0
            if not math.isfinite(z) or not math.isfinite(chord) or (z and not chord):
                raise ValueError('invalid arc')
            length+=chord*(math.atan(z)*(z+1/z) if z>1e-9 else 1)
        paths.append(dict(layer=layer,vertices=pts,drawing_length=round(length,6)))
    for i,(code,val) in enumerate(pairs+[('0','EOF')]):
        if code=='9' and val=='$INSUNITS' and i+1<len(pairs):
            unit=pairs[i+1][1].strip()
        if code=='0':
            try:record()
            except (IndexError,ValueError):errors[kind]+=1
            kind=val.strip()
            fields.clear()
            bulges.clear()
            if kind=='ENDSEC':entity=False
        elif kind=='SECTION' and code=='2':
            entity=val.strip()=='ENTITIES'
        else:
            if kind=='LWPOLYLINE' and code=='10':bulges.append('0')
            if kind=='LWPOLYLINE' and code=='42' and bulges:bulges[-1]=val
            fields[code].append(val)
    return dict(file=str(p),INSUNITS=unit,lines=paths,annotations=texts,skipped=dict(errors))

"""Identify routed plan segments and labeled vertical distances in common units."""
import re

def link_paths(docs):
    candidates=defaultdict(list)
    vertical=defaultdict(list)
    for doc in docs:
        if not doc:continue
        feet={'1':1/12,'2':1,'4':1/304.8,'5':1/30.48,'6':1/0.3048}.get(doc['INSUNITS'])
        if feet is None:continue
        name=Path(doc['file']).name
        if re.search('superseded|obsolete|void',name,re.I):continue
        for seg in doc['lines']:
            hit=re.search(r'(?:^|[-_ ])(?:route|rte|run)[-_ ](.+)$',seg['layer'],re.I)
            if hit:
                candidates[hit[1].upper()].append((name,seg['drawing_length']*feet))
        for _,x,y,text in doc['annotations']:
            m=re.fullmatch(r'\s*([\w.-]+)\s+(?:rise|vertical)\s*[:=]?\s*(\d+(?:\.\d+)?)\s*(ft|feet|\x27|mm|cm|m|in)\s*',text,re.I)
            if m:
                factor={'mm':1/304.8,'cm':1/30.48,'m':1/0.3048,'in':1/12}.get(m[3].lower(),1)
                vertical[m[1].upper()].append((name,float(m[2])*factor))
    for key,records in sorted(candidates.items()):
        if len(records)!=1 or len(vertical[key])!=1:continue
        source,h=records[0]
        other,v=vertical[key][0]
        yield dict(label=key,plan_ft=h,rise_ft=v,distance_ft=round(h+v,6),plan=source,riser=other)


def terms(s):
    return set(re.findall('[a-z0-9]{3,}',s.lower())) - set("the project for and from this task work file files all not with under any first read that required one see you task your into each must use are here will".split())

def extract(p):
    ext=p.suffix.lower()
    if ext=='.eml':
        from email import policy
        from email.parser import BytesParser
        with p.open('rb') as f:
            msg=BytesParser(policy=policy.default).parse(f)
        body=msg.get_body(preferencelist=('plain','html'))
        text=body.get_content() if body else ''
        return str(msg['Date'])+' | '+str(msg['Subject'])+'\n'+re.sub('<[^>]*>',' ',text)[:12000]
    if ext=='.pdf' and shutil.which('pdftotext'):
        return subprocess.run(['pdftotext','-layout','-f','1','-l','20',str(p),'-'],capture_output=True,timeout=8).stdout[:140000].decode(errors='ignore')
    if ext=='.pdf':
        try:
            import fitz
            with fitz.open(str(p)) as f:
                return '\n'.join(f[i].get_text() for i in range(min(20,len(f))))[:140000]
        except ImportError:
            from pypdf import PdfReader
            return '\n'.join(page.extract_text() for page in PdfReader(p).pages[:16])[:140000]
    if ext=='.docx':
        with ZipFile(p) as doc:
            tree=ElementTree.fromstring(doc.read('word/document.xml'))
            return '\n'.join(' '.join(n.itertext()) for n in tree.iter() if n.tag.endswith('}p'))
    if ext=='.xlsx':
        import openpyxl
        book=openpyxl.load_workbook(p,read_only=True,data_only=True)
        parts=[]
        for ws in book.worksheets[:8]:
            parts.append('SHEET '+ws.title)
            for r in ws.iter_rows(max_row=48,max_col=22,values_only=True):
                text='|'.join('' if x is None else str(x) for x in r).rstrip('|')
                if text: parts.append(text[:600])
        book.close()
        return '\n'.join(parts)
    if ext in ('.png','.jpg','.jpeg') and shutil.which('tesseract'):
        return subprocess.run(['tesseract',str(p),'stdout'],capture_output=True,timeout=10).stdout.decode(errors='ignore')
    if ext=='.dxf':
        data=p.read_bytes()[:2000000].decode(errors='ignore').splitlines()
        return '\n'.join(data[i+1] for i in range(len(data)-1) if data[i].strip()=='1' and len(data[i+1])>3)
    if ext not in ('.txt','.csv','.md','.json','.tsv','.rst','.xml','.log','.ifc'):return ''
    data=p.read_bytes()[:110000].decode('utf-8-sig',errors='replace')
    if ext=='.json':
        return json.dumps(json.loads(data),ensure_ascii=False,separators=(',',':'))
    return data

def main():
    brief,mode=sys.argv[1:3]
    keywords=terms(brief)
    roots=[Path.cwd()] if str(Path.cwd()).startswith(('/filesystem','/app/files','/workspace')) else []
    for s in ['/filesystem','/app/files']:
        if not roots and Path(s).is_dir():roots.append(Path(s))
    if not roots and Path.cwd()!=Path('/'): roots.append(Path.cwd())
    files={}
    for root in roots:
        for folder,dirs,names in os.walk(root):
            dirs[:]=[x for x in sorted(dirs) if not x.startswith('.') and x.lower() not in {'tests','verifier','node_modules','output','submission','__pycache__'}]
            if len(files)>1800: break
            for name in sorted(names):
                p=Path(folder)/name
                if p.is_symlink() or name.lower() in {'task.md','instruction.md'} or p.suffix.lower() not in (
                     '.csv','.pdf','.docx','.xlsx','.txt','.md','.json','.tsv','.dxf','.ifc','.png','.jpg','.jpeg','.log','.eml'):continue
                files.setdefault(name,p)
    def rank(p):
        s=str(p).lower()
        return (10*(p.name.lower() in brief.lower())+4*len(terms(p.stem)&keywords)+
                len(terms(str(p.parent))&keywords)+3*bool(re.search('template|contract|schedule|register|criteria|brief',s))
                -12*bool(re.search('archive|superseded|obsolete',s)))
    ordered=sorted(files.values(),key=rank,reverse=True)
    if mode=='.docx':
        records=[]
        numeric=[]
        ids={t for t in keywords if re.search('[0-9]',t) and not re.fullmatch('20[0-9]{2}',t)}
        for p in ordered[:90]:
            if p.suffix.lower() in ('.png','.jpg','.jpeg','.ifc','.dxf') or p.stat().st_size>16000000:
                continue
            try:
                data=extract(p)
            except Exception:
                continue
            lines=[' '.join(l.split())[:500] for l in data.splitlines() if l.strip()]
            if not lines:continue
            features=terms(p.stem)
            numeric.append((p.name,data))
            def row_weight(x):
                i,l=x
                ts=terms(l)
                return (len(keywords & ts)+6*len(ids & ts)+1.4*bool(re.search(r'\d\s*(mm|[°%]|ps[if]|ft|mph|kva|min|kg|m/s|kw|mv|kips?)\b',l,re.I))
                        +bool(re.search(r'limit|shall|criteria|amend|revis|govern|must|maximum|minimum',l,re.I)))
            best=sorted(enumerate(lines),key=row_weight,reverse=True)[:10]
            value=rank(p)+2*row_weight(best[0])+2*len(features&keywords)
            picks=sorted({0,*[i for i,l in best[:6]]})
            block='\n'.join(lines[i][:230] for i in picks)
            if p.suffix.lower() in ('.csv','.tsv','.log') and len(lines)>10:
                block=lines[0][:210]+'\n'+lines[1][:210]+'\nFinal row: '+lines[-1][:225]+'\n'+block[200:]
            records.append((value,p,block))
        if 'findings' in globals():
            traces=findings(numeric)
            if traces:print(traces[:1250])
        print('Available inputs:',', '.join(p.name for p in ordered[:38])[:1200])
        for _,p,block in sorted(records,key=lambda r:-r[0])[:17]:
            print('\nSOURCE '+p.name+'\n'+block[:790])
        return
    if mode=='.zip' and re.search(r'circuit|conductor|riser|cable',brief,re.I):
        docs=[]
        for p in [f for f in ordered if f.suffix.lower()=='.dxf'][:28]:
            try: docs.append(measure(p))
            except (OSError,ValueError): continue
        links=list(link_paths(docs))
        if links:
            Path('/tmp/plan_lengths.json').write_text(json.dumps(links))
            print('Measured plan and vertical pairs in /tmp/plan_lengths.json. Fields:',links[0])
            print('Plan + rise in feet before other allowances:',', '.join(v['label']+'='+str(v['distance_ft']) for v in links)[:900])
    print('Inventory (ranked):',', '.join(p.name for p in ordered[:44])[:1100])
    for p in ordered[:(5 if mode=='.ifc' else 15)]:
        try:
            if p.stat().st_size>24_000_000: continue
            data=extract(p)
            if not data:continue
            lines=[' '.join(l.split()) for l in data.splitlines() if l.strip()]
            if mode=='.ifc':
                if p.suffix.lower()=='.json':
                    # Keep requirements intact for numerical checks. The language
                    # model receives its own bounded excerpt separately.
                    if len(data)>46000:continue
                elif p.suffix.lower()=='.md':
                    data='\n'.join(l for l in lines if re.search('property|pset|network|identity|IfcText|IfcReal|IfcInteger|[Ss]torey|[Ff]loor|[Hh]eight',l))[:1750]
                else:continue
            else:
                top=sorted(enumerate(lines),key=lambda item:len(terms(item[1])&keywords),reverse=True)[:6]
                pick=sorted({0,1,*[i for i,l in top]})
                data='\n'.join(lines[i][:280] for i in pick if i<len(lines))[:780]
            print('\nSOURCE',p, '\n'+data)
        except Exception as exc:
            print(p.name,'unavailable',type(exc).__name__)
if __name__=='__main__': main()
