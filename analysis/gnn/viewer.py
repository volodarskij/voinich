"""Standalone interactive notebook using the scored, held-out predictions."""
from common import *
from archive import TITLE
import json
def build():
    def rows(name):return read(D/(name+'.tsv'))
    data={name:rows('roles/'+name) for name in ('classes','nodes','transitions')}
    data['squares']=[r for r in rows('patterns/motifs') if r['complete']=='1' and r['dimension']=='2']
    data['pairs']=[[r['word_a'],r['word_b'],int(r['fold']),int(r['actual']),*[float(r[k+'_rank']) for k in ('form','graph','hybrid')]]
        for r in rows('recovery/pairs') if r['actual']=='1' or min(float(r[k+'_rank']) for k in ('form','graph','hybrid'))<=50]
    data['scores']=rows('recovery/scores')
    data['audit']=rows('out/audit')
    data['proof']={ed:{r['id']:r['words'] for r in read(DATA/f'{ed}_test_gold.tsv')} for ed in EDS}
    data['observed']={ed:{r['left']+'/'+r['right']:r['addresses'] for r in rows('out/arcs') if r['ed']==ed} for ed in EDS}
    data['forecasts']={}
    for ed in EDS:
        with np.load(OUT/f'predict_{ed}.npz') as z:
            assert z['words'].tolist()==[r['word'] for r in data['nodes']]
            data['forecasts'][ed]={k:z[k].tolist() for k in ['train','test','full','plain','reference']}
    raw=json.dumps(data,ensure_ascii=False,separators=(',',':'),allow_nan=False)
    template=(D/'template.html').read_text()
    assert '</' not in raw and template.count('@DATA@')==1
    dest=BASE/(TITLE+'.html')
    dest.write_text(template.replace('@DATA@',raw))
    print(dest.name,dest.stat().st_size)
if __name__=='__main__':build()
