"""Generate a standalone line reader with linked scores and optional measured gaps."""
import json
from package import TITLE,BASE
from assess import *

def payload(ed):
    batch=data(ed);viewer={}
    metrics={r['method']:r for r in load('out/accuracy') if r['ed']==ed and r['scope']=='all'}
    ink=defaultdict(dict)
    if ed=='ZL':
        for r in load('validation/measurements'):
            if r['ink']:ink[r['id']][int(r['k'])-1]=round(float(r['ink'])/float(r['h']),3)
    for r in batch:
        record=dict(text=r['text'],g=''.join(r['g']))
        for k in ['hidden','large','hybrid','open','bpe']:
            m=r['m'][k]
            if k=='bpe':record[k]=''.join(map(str,m.astype(int)))
            else:
                q=(r['s'][k]*100000).astype(int)
                assert np.array_equal(q>=50000,m)
                record[k]=q.tolist()
        if ink[r['id']]:record['ink']=ink[r['id']]
        viewer[r['id']]=record
    return dict(lines=viewer,metrics=metrics,
        costs={r['method']:round(float(r['bpc']),5) for r in load('out/prediction') if r['ed']==ed})
if __name__=='__main__':
    data={ed:payload(ed) for ed in ['ZL','IT']}
    doc=(D/'template.html').read_text().replace('___DATA___',json.dumps(data,ensure_ascii=False,separators=(',',':')))
    (BASE/(TITLE+'.html')).write_text(doc)
