"""Line concordance (no reading is inferred or silently chosen)."""
from corpus61 import *
import base64

def build():
    meta={}; names={}; rows={}; scans=defaultdict(list)
    for version,path in iv.FILES.items():
        for line in path.read_text().splitlines():
            p=re.match(r'^<(f\w+)>',line)
            if p:meta.setdefault(p[1],dict(re.findall(r'\$([A-Z])=(\w)',line)))
            m=re.fullmatch(r'<(f\w+)\.(\d+),(.\w\w)>\s*(.*)',line)
            if not m:continue
            pg,no,typ,t=m.groups()
            item=rows.setdefault((pg,int(no)),dict(page=pg,locus=pg+'.'+no,ZL_type='',ZL='',IT_type='',IT=''))
            assert not item[version]
            item[version+'_type']=typ
            item[version]=t
    for line in csv.DictReader((BASE.parent/'stage27/anchors/yale.tsv').open(),delimiter='\t'):
        for label in re.findall(r'\d+[rv]',line['label']):
            scans['f'+label].append(line['scan'])
    scans['fRos']=['1006231']
    data={}; out=[]
    for page in meta:
        part=[row for (p,n),row in sorted(rows.items()) if p==page]
        root=re.sub(r'([rv])\d+$',r'\1',page)
        ids=scans[root];assert ids,page
        cache=BASE.parent/'stage38/cache'/(page+'.jpg')
        local='../stage38/cache/'+cache.name if cache.is_file() else ''
        data[page]=dict(ids=ids,local=local,meta=meta[page],lines=part)
        out.extend(part)
    assert len(out)==5386 and sum(bool(r['ZL']) for r in out)==5385 and sum(bool(r['IT']) for r in out)==5215
    save('manuscript.tsv',out)
    tpl=(BASE/'reader.template').read_text()
    (BASE/'reader.html').write_text(tpl.replace('/*DATA*/',json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')))
    print(len(data),len(out),sum(bool(p['local']) for p in data.values()))
if __name__=='__main__':build()
