"""Extract delivery clauses without task IDs or evaluator metadata."""
import re
from pathlib import PurePosixPath

FILE = re.compile(r"(?<![\w./-])(?:[\w.-]+/|/)*[\w.-]+\.(?:docx|xlsx|zip|ifc|py|pdf|csv|json|dwg|dxf|pptx|txt|md)\b",re.I)
ACTION = re.compile(r"\b(?:sav(?:e|ed)|writ(?:e|ten)|deliver(?:able|ed)?|submit|named|create|produce|emit|export|script at|return)\b",re.I)
APP = re.compile(r"work package|case tracking|close the case|on the case|document store|log a scheduling|openproject",re.I)

# Permit spaces only when an explicit action, directory prefix or balanced
# quotation marks delimit the beginning. Avoid treating prose as part of a path.
SPACED = re.compile(
    r"""(?:[\x60"']|\b(?:as|named|script at|deliverable to|submit|save|write)\s+|(?=(?:/[\w.-]+/|(?:output|submission)/)))"""
    r"""(?P<path>(?!(?:[\w.-]+ ){1,7}(?:as|named) )(?:[\w.-]+/|/)*[\w.-]+(?: [\w.-]+){1,8}\.(?:docx|xlsx|zip|ifc|py|pdf|csv|json|dwg|dxf|pptx|txt|md))\b""",
    re.I,
)

def candidates(brief):
    spaced = [(m.start('path'),m.end('path'),m['path']) for m in SPACED.finditer(brief)]
    plain = [(m.start(),m.end(),m[0]) for m in FILE.finditer(brief)
             if not any(a<=m.start()<b for a,b,_ in spaced)]
    for start,end,value in sorted(plain+spaced):
        p = PurePosixPath(value)
        if '..' in p.parts or (p.is_absolute() and not str(p).startswith(('/app/','/filesystem/'))):
            continue
        before = brief[max(0,start-110):start].split('\n')[-1].split('. ')[-1]
        folder = bool({'output','outputs','deliverables','submission'}.intersection(q.lower() for q in p.parent.parts))
        if folder or ACTION.search(before):
            weight = 3*bool(ACTION.search(before)) + 2*folder + p.is_absolute()
            yield weight, str(p), start, end

def destinations(brief):
    paths = []
    for _, p, *_ in sorted(candidates(brief), key=lambda x:-x[0]):
        if not any(q==p or q.endswith('/'+p) for q in paths):
            paths.append(p)
    if not paths and re.search(r'\bsave\b[^\n]{0,100}\bunder\s+[\x60"]?output/',brief,re.I):
        paths.append('output/')
    return paths[:12]

def excerpt(brief, limit=900):
    if len(brief)<=limit:
        return brief
    spans=[]
    for w,p,a,b in candidates(brief):
        spans.append((w, max(0,a-112), min(len(brief),b+66)))
    for m in APP.finditer(brief):
        spans.append((4,max(0,m.start()-86),min(len(brief),m.end()+68)))
    keep=[(0, min(240,limit)), (len(brief)-min(220,limit//3),len(brief))]
    def merge(spans):
        out=[]
        for a,b in sorted(spans):
            if out and out[-1][1]>=a:
                out[-1]=(out[-1][0],max(out[-1][1],b))
            else:
                out.append((a,b))
        return out
    def render(spans):
        return '\n…\n'.join(brief[a:b] for a,b in merge(spans))
    for _,a,b in sorted(spans, reverse=True):
        if len(render(keep+[(a,b)]))<=limit:
            keep.append((a,b))
    extra=limit-len(render(keep))
    if extra>0:
        keep[0]=(0,keep[0][1]+extra)
    return render(keep)[:limit]
