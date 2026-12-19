import json,base64,re
from pathlib import Path
src=Path('../../stage38/theme/pics')
a=json.load(open('features.json'))
if src.is_dir():
 pics={d['p']:base64.b64encode((src/(d['id']+'.jpg')).read_bytes()).decode() for d in a}
else:
 pics=json.loads(Path('photos.json').read_text())
D=[dict(p=d['p'],url=d['url'],lab=d['lab'],words=' '.join(d['zl'][:16])) for d in a]
template=Path('template.html').read_text()
Path('../atlas.html').write_text(template.replace('/*RAW*/',json.dumps([D,json.load(open('choices.json')),pics],separators=(',',':'))))
