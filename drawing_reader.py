"""Optional drawing evidence reader. Runtime uses only the offline data in the harness."""
import io,re,math
from PIL import Image
from pathlib import PurePosixPath
import shlex

async def drawing_evidence(session, max_images=10, limit=4800):
    from tesserocr import PyTessBaseAPI, PSM, RIL
    names=await session.exec("find . -maxdepth 4 -type f \\( -iname '*.png' -o -iname '*.jpg' \\) -not -path '*/tests/*' -not -path '*/output/*' | sort | head -30",10)
    files=names.get('output','').splitlines()[:max_images]
    if not files:return ''
    result=[]
    with PyTessBaseAPI(path='/opt/harness/tessdata',lang='eng',psm=PSM.SPARSE_TEXT) as api:
        for name in files:
            p=PurePosixPath(name)
            if p.is_absolute() or '..' in p.parts:continue
            raw=await session.read_file(name)
            if len(raw)>12000000:continue
            with Image.open(io.BytesIO(raw)) as image:
                if image.width*image.height>36000000: continue
                api.SetImage(image.convert('RGB'))
                api.Recognize()
                it=api.GetIterator()
                if not it:continue
                lines=[]
                while True:
                    text=(it.GetUTF8Text(RIL.TEXTLINE) or '').strip()
                    confidence=it.Confidence(RIL.TEXTLINE)
                    box=it.BoundingBox(RIL.TEXTLINE)
                    if confidence>60 and len(text)>4 and box:
                        weight=confidence+25*bool(re.search(r'\d',text))+20*bool(re.search(r'\b(mm|ft|clear|typ|grid|level|height|width|spacing)\b',text,re.I))
                        lines.append((weight,f"{box[0]},{box[1]} {text[:110]}"))
                    if not it.Next(RIL.TEXTLINE):break
                picks=[t for w,t in sorted(lines,reverse=True)]
                result.append(f"Sheet {name} pixels {image.size} tentative annotations at x,y\n"+'\n'.join(picks)[:limit//len(files)])
    return '\n'.join(result)
