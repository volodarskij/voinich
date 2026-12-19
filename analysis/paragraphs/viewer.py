"""Offline inspection for both editions, with no external requests."""
from levels import *
TITLE='Войнич_абзацы'

def build():
    def read(name):return load_table(D/'results'/f'{name}.tsv')
    corpus={}
    for ed in ('ZL','IT'):
        for p in pages(ed):
            for j,part in enumerate(split_page(p),1):
                corpus[ed,p['id'],j]=[' '.join(w or '…' for w in line['words']) for line in part['lines']]
    mapping={r['scope']:list(map(int,r['mapping'])) for r in read('agreement') if r['mapping']}
    profiles={(r['ed'],r['fold'],int(r['state'])):r for r in read('profiles')}
    info={r['page']:dict(q=r['q'],f=r['fold'],lang=r['lang'],n=int(r['paired']),matches=int(r['matches']),
                          ZL=[],IT=[]) for r in read('sequences')}
    for r,v in zip(read('states'),read('scores'),strict=True):
        ed=r['ed']
        if ed not in ('ZL','IT'):continue
        pid=r['page']
        j=int(r['para'])
        assert all(r[k]==v[k] for k in ('ed','fold','page','para'))
        order=mapping[r['fold']] if ed=='IT' else [1,2,3,4]
        def vec(key):
            return [round(float(r[key+str(order.index(s)+1)]),7) for s in range(1,5)]
        state=int(r['label'])
        val=dict(text=corpus[ed,pid,j],first=r['start'],last=r['end'],words=int(r['words']),
                 label=order[state-1],raw=state,votes=int(r['votes']),prior=vec('prior'),post=vec('post'),
                 fav=profiles[ed,r['fold'],state]['signature'],match=0,gain=round(float(v['gain']),5))
        assert len(info[pid][ed])==j-1
        info[pid][ed].append(val)
    for r in read('pairs'):
        p=info[r['page']]
        a,b=int(r['zl']),int(r['it'])
        p['ZL'][a-1]['match']=b
        p['IT'][b-1]['match']=a
        assert p['ZL'][a-1]['label']==int(r['z_label'])
        assert p['IT'][b-1]['label']==int(r['i_aligned'])
    return info

if __name__=='__main__':
    text=(D/'viewer.template').read_text().replace('INSERT_DATA',json.dumps(build(),ensure_ascii=False,separators=(',',':')))
    (D.parents[1]/(TITLE+'.html')).write_text(text)
