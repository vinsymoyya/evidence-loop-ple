"""Download and verify OCR language data at install time only."""
import hashlib,urllib.request
from pathlib import Path
url='https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/eng.traineddata'
data=urllib.request.urlopen(url,timeout=80).read()
if hashlib.sha256(data).hexdigest()!='7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2':
    raise RuntimeError('Unexpected English language data')
path=Path('/opt/harness/tessdata')
path.mkdir(exist_ok=True)
(path/'eng.traineddata').write_bytes(data)
