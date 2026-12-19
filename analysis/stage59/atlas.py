from pathlib import Path
import base64,json,csv
D=Path(__file__).resolve().parent
A=D.parent
data=json.loads((D/'dial.json').read_text())
data['anchors']=[[int(r['x']),int(r['y'])] for r in sorted(csv.DictReader((A/'stage32/column/key.tsv').open(),delimiter='\t'),key=lambda r:int(r['locus'])) if r['kind']=='Q' and int(r['locus'])%17==1]
data['starpoints']=[[int(z) for z in pt.split(',')] for r in csv.DictReader((A/'stage39/witness/extra.tsv').open(),delimiter='\t') if r['page']=='f67r1' for pt in r['centres'].split()]
pages=['f57v','f67v1','f67v2','f67r2','f67r1']
data['sources']={r['file'].split('/')[-1][:-8]:r['url'] for r in csv.DictReader((A/'stage39/witness/regions.tsv').open(),delimiter='\t') if r['file'].endswith('full.jpg')}
data['sources']['f57v']='https://collections.library.yale.edu/iiif/2/1006187/full/full/0/default.jpg'
data['images']={}
for p in pages:
    path=A/'stage32/radial/f57v.jpg' if p=='f57v' else A/f'stage39/witness/view/{p}full.jpg'
    data['images'][p]='data:image/jpeg;base64,'+base64.b64encode(path.read_bytes()).decode()
assert len(data['anchors'])==4 and len(data['starpoints'])==21
assert all(p in data['sources'] for p in pages)
(D/'atlas.html').write_text((D/'template.html').read_text().replace('const d=DATA','const d='+json.dumps(data,ensure_ascii=False,separators=(',',':'))))
