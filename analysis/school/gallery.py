"""Supply the offline viewer with glyph locations. Scans are unchanged."""
import json, csv, zipfile
from collections import Counter,defaultdict
from pathlib import Path
base=Path(__file__).resolve().parent
rows=defaultdict(list)
images={}
with zipfile.ZipFile(base.parent/'stage30/refs/explorer.zip') as archive:
    for source,folder in [('stage38/ink/all.tsv','stage38/cache'),('school/motor/h1_boxes.tsv','stage34/hand/cache')]:
        with (base.parent/source).open() as f:
            for r in csv.DictReader(f,delimiter='\t'):
                block,p=r['sheet'],r['p']
                if block not in ('F1','F3','H1'):continue
                if p not in images:
                    meta=json.loads(archive.read('data/v1/folio/'+p+'.json'))
                    name=folder+'/'+p+'.jpg'
                    assert (base.parent/name).exists()
                    images[p]=['../'+name,meta['width'],meta['height']]
                rows[r['pre'],r['g'],r['post']].append([block,p,r['line'].split('.')[1],r['eva'],
                    *[int(r[k]) for k in ('x','y','w','h','ix')]])
items=[]
for key,values in rows.items():
    c=Counter(x[0] for x in values)
    if len(c)==3 and min(c.values())>=4:
        items.append([key,sorted(values,key=lambda x:(x[1],x[-1]))])
items.sort(key=lambda t:(-min(Counter(x[0] for x in t[1]).values()),t[0]))
assert len(items)==15 and len(images)==10
(base/'locations.js').write_text('const samples='+json.dumps([items,images],separators=(',',':'))+';\n')
print(len(items),sum(len(x[1]) for x in items),'boxes')
