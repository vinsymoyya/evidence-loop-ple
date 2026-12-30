"""Read generated tables without evaluating spreadsheet formulas or changing output."""
import csv
import io
import json
import math
import re
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile


def sheets(file):
    """Return sparse columns in workbook order, retaining blank interior cells."""
    with ZipFile(file) as z:
        if sum(i.file_size for i in z.infolist())>32_000_000:
            raise ValueError("workbook too large")
        def xml(key):
            return ET.fromstring(z.read(key))
        strings=[''.join(s.itertext()) for s in xml('xl/sharedStrings.xml')] if 'xl/sharedStrings.xml' in z.namelist() else []
        rels={r.get('Id'):r.get('Target') for r in xml('xl/_rels/workbook.xml.rels')}
        for sheet in xml('xl/workbook.xml').findall('.//{*}sheet'):
            rid=next(v for k,v in sheet.attrib.items() if k.endswith('}id'))
            key=rels[rid]
            rows=[]
            for row in xml(key.lstrip('/') if key.startswith('/') else 'xl/'+key).findall('.//{*}row'):
                cells=[]
                for c in row.findall('{*}c'):
                    index=0
                    for ch in re.match('[A-Z]+',c.get('r','')).group():
                        index=index*26+ord(ch)-64
                    if not 1<=index<=256:
                        continue
                    cells+=['']*max(0,index-len(cells))
                    val=c.findtext('{*}v','')
                    if c.find('{*}f') is not None:
                        val='='+c.findtext('{*}f','')
                    elif c.get('t')=='s':
                        val=strings[int(val)]
                    elif c.get('t')=='inlineStr':
                        val=''.join(c.itertext())
                    cells[index-1]=val.strip()
                if any(cells):
                    rows.append(cells)
            yield sheet.get('name'),rows


def field(s):
    return re.sub('[^a-z0-9]+','_',s.lower()).strip('_')


def audit(name,rows,measured):
    """Warnings for review only. No guessed values, compliance or approval."""
    if len(rows)<2:
        return [name+' has no data rows']
    header=list(map(field,rows[0]))
    data=rows[1:]
    issues=[]
    if any(n>1 and k for k,n in Counter(header).items()):
        issues.append(name+' has duplicate column names')
    def col(i):
        return [r[i].strip() if i<len(r) else '' for r in data]
    for i,k in enumerate(header):
        values=col(i)
        if not k:
            continue
        if not any(values):
            issues.append(name+' blank column '+k)
        elif re.search(r'_(?:usd|plf|ft|kips|in|sf|a|m|v|mm)$',k):
            bad=0
            for v in values:
                if not v or v.startswith('='):
                    continue
                try:
                    bad+=int(not math.isfinite(float(v.replace(',',''))))
                except ValueError:
                    bad+=1
            if bad:
                issues.append(f'{name} {k} has {bad} nonnumeric values')
    ids=[i for i,k in enumerate(header) if k in ('circuit','circuit_id','circuit_number')]
    lens=[i for i,k in enumerate(header) if k in ('length_ft','route_length_ft','length_m')]
    if len(ids)==len(lens)==1 and measured:
        keys=[k.upper() for k in col(ids[0])]
        scale=1/0.3048 if header[lens[0]]=='length_m' else 1
        if any(n>1 for n in Counter(keys).values()):
            issues.append(name+' duplicate circuit IDs')
        missing=measured.keys()-set(keys)
        if missing:
            issues.append(f'{name} missing {len(missing)} measured IDs')
        short=[]
        for key,val in zip(keys,col(lens[0])):
            if key not in measured:
                continue
            try:
                value=float(val)*scale
            except ValueError:
                continue
            if value<measured[key]-0.01:
                short.append((key,value,measured[key]))
        if short:
            issues.append(f'{name} {len(short)} lengths below plan plus rise (ID, ft, minimum ft) {short[:2]}')
    return issues


def drawn_entity(file):
    """Screen text DXF group pairs for a drawing entity, ignoring tables and blocks.

    This is a presence check only. A dimension or a label alone does not
    establish that any required schedule has been drawn.
    """
    recognized={'LINE','LWPOLYLINE','POLYLINE','ARC','CIRCLE','ELLIPSE','TEXT',
                'MTEXT','INSERT','DIMENSION','POINT','SPLINE','HATCH','SOLID',
                '3DFACE','LEADER','MULTILEADER','ACAD_TABLE','MESH','3DSOLID'}
    if file.stat().st_size>16_000_000:
        raise ValueError('large DXF needs a dedicated reader')
    section=None
    with file.open('rb') as stream:
        for code in stream:
            value=stream.readline()
            if not value:
                raise ValueError('unpaired DXF group')
            group=int(code.removeprefix(b'\xef\xbb\xbf').strip())
            if group==999:
                continue
            token=value.strip().decode('latin-1').upper()
            if group==0 and token=='SECTION':
                section='?'
            elif group==2 and section=='?':
                section=token
            elif group==0 and token in ('ENDSEC','EOF'):
                section=None
            elif group==0 and section=='ENTITIES' and token in recognized:
                return True
    return False


def evaluate(root,measurements):
    files=sorted(p for p in root.rglob('*') if p.is_file() and not p.is_symlink() and root.resolve() in p.resolve().parents)
    warnings=[]
    populated=[]
    for p in files:
        name=p.relative_to(root).as_posix()
        if not p.stat().st_size:
            warnings.append(p.name+' is empty')
            continue
        try:
            if p.suffix.lower()=='.dxf':
                if drawn_entity(p):
                    populated.append((name,'drawing'))
                else:
                    warnings.append(p.name+' has no recognized entity in ENTITIES')
            if p.suffix.lower()=='.xlsx':
                for key,rows in sheets(p):
                    if len(rows)>1:
                        populated.append((name,key))
                    warnings.extend(audit(p.name+'/'+key,rows,measurements))
            if p.suffix.lower()=='.csv' and p.stat().st_size<8_000_000:
                with p.open(encoding='utf-8-sig',newline='') as f:
                    rows=[r for r in csv.reader(f) if any(cell.strip() for cell in r)]
                    if len(rows)>1:
                        populated.append((name,'table'))
                    warnings.extend(audit(p.name,rows,measurements))
        except Exception as exc:
            warnings.append(p.name+' inspection failed '+type(exc).__name__)
    return dict(files=[p.relative_to(root).as_posix() for p in files if p.stat().st_size],
                populated=populated, count=len(warnings), issues=warnings[:16])


def prefer(previous,current):
    # A retry cannot quietly drop even one file from the previous delivery.
    if not current or not current.get('files'):
        return False
    if not previous:
        return True
    if not set(previous['files']).issubset(current['files']):
        return False
    if not set(map(tuple,previous.get('populated',()))).issubset(
            map(tuple,current.get('populated',()))):
        return False
    return (current['failed'],current['count'],-len(current['files'])) < (
            previous['failed'],previous['count'],-len(previous['files']))


if __name__=='__main__':
    import sys
    lengths=Path('/tmp/plan_lengths.json')
    measurements={d['label']:d['distance_ft'] for d in json.loads(lengths.read_text())} if lengths.is_file() else {}
    print(json.dumps(evaluate(Path(sys.argv[1]),measurements)))
