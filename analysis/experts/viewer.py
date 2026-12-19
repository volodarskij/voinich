"""Portable viewer. A little-endian binary block per line, direction and start."""
from analyze import ABC,Corpus,SEEDS,collect,read,D
from package import TITLE,BASE
import json,base64
import numpy as np

def blob(a):
    return base64.b64encode(a.tobytes()).decode('ascii')

def edition(ed):
    c=Corpus(ed,'test','fwd')
    rows={}
    with np.load(D/f'out/{ed}_cuts.npz') as z:
        marks=np.column_stack([z[k] for k in ('local3','gates','combined')]).astype('<f4')
        for i,k in enumerate(c.ids):
            begin,end=z['ends'][i:i+2]
            assert end-begin==c.n[i]-1
            g=c.gold[i]
            rows[k]=[g['words'],g['cuts'],blob(marks[begin:end])]
    for direction in ('fwd','rev'):
        for seed in SEEDS:
            z=collect(ed,'test',direction,seed)
            p=np.column_stack((z['gate'],z['py'])).astype('<f4')
            a=np.column_stack((z['pred'],z['best'])).astype('u1')
            for i,k in enumerate(c.ids):
                sl=slice(*c.pos[i:i+2])
                rows[k].append(base64.b64encode(p[sl].tobytes()+a[sl].tobytes()).decode())
    return rows

def build():
    data={name:read(D/f'out/{name}.tsv') for name in ['chosen','roles','classification','cuts','scores','cuts_control']}
    data.update(abc=ABC+'·',**{ed:edition(ed) for ed in ['ZL','IT']})
    raw=json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    assert '</' not in raw
    template=(D/'template.html').read_text()
    assert template.count('@DATA@')==1
    dest=BASE/(TITLE+'.html')
    dest.write_text(template.replace('@DATA@',raw))
    print(dest,dest.stat().st_size)
if __name__=='__main__':build()
