"""Generate the offline result explorer from cross-fitted predictions."""
import csv,json
from pathlib import Path
import numpy as np
from sequence.inputs import read
here=Path(__file__).resolve().parent
def read_rows(p):
    with p.open() as f:return list(csv.DictReader(f,delimiter='\t'))
def make(ed):
    folder=here/'sequence'/ed
    rows=read_rows(folder/'calibrated.tsv')
    events=read_rows(folder/'events.tsv')
    lines={r.name:[w or '…' for w in r.words] for r in read(ed) if r.kind=='P0'}
    by_task=[{},{}]
    for r,e in zip(rows,events,strict=True):
        assert r['id']==e['id'] and e['word']==r['real']
        task=int(e['task'])
        page=e['page_id']
        locus,w=r['id'].rsplit('.w',1)
        assert lines[locus][int(w)-1]==r['real']
        vals=[]
        for key in ['observed','expected','p_before','p_after','p_distant']:
            vals.append([int(v) if key=='observed' else round(v,5) for v in map(float,r[key].split(','))])
        by_task[task].setdefault(page,[]).append([r['id'],r['frame'],r['real'],r['previous'],r['updated'],r['distant'],*vals])
    return {'tasks':by_task,'lines':lines}
stuff=json.dumps({e:make(e) for e in ('ZL','IT')},separators=(',',':'),ensure_ascii=False)
dest=here.parents[1]/'Войнич_память.html'
dest.write_text((here/'explorer.template').read_text().replace('DATA_REPLACE',stuff))
print(dest,dest.stat().st_size)
