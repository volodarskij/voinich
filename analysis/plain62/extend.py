"""Explicitly post-hoc tests after observing dropped singletons in P14."""
from anyword import *
def additional(lines):
    words=[w for l in lines for w in l]
    for n in (1,2):
        yield 'short'+str(n),[mask(w) for w in words if len(w)>n or w=='|']
    for i,strip in enumerate((lambda x:x[1:],lambda x:x[:-1],lambda x:x[1:-1])):
        yield 'strip'+str(i),[mask(w) for l in lines for w in strip(l)]
def run(mode):
    rows=[(b['id'],b['lines']) for b in json.loads((D/'trial/blind.json').read_text())] if mode=='trial' else [(k,r) for k,r,w in real('IT' if mode=='IT' else 'ZL',mode=='shuffle') if not w]
    batch=[(p,k+sign,l[::d]) for p,r in rows for k,l in additional(r) if len(l)>=59 for sign,d in [('+',1),('-',-1)]]
    hits=solve(batch,sources())
    write('extra_'+mode+'.tsv',hits,'page order pos source start alphabet after_hits after_n')
    print(mode,len(batch),sum(sum(w[i:i+59].count(UNSEEN)<=5 for i in range(len(w)-58)) for _,_,w in batch),len(hits),flush=True)
def score():
    def read(name):
        with (OUT/name).open() as f:return list(csv.DictReader(f,delimiter='\t'))
    truth=json.loads((D/'trial/truth.json').read_text())
    pred={x['sample']:x for x in read('predictions.tsv')}
    table=[]
    for x in truth:
        i=x['id'];p=pred[i]
        blind=p['source']==x['source'] and int(p['start'])==x['start'] and int(p['length'])==x['length'] if x['source'] else p['source']=='-'
        b=[]
        for name in ('any_trial.tsv','extra_trial.tsv'):
            hh=[a for a in read(name) if a['page']==i]
            b.append(sorted(set(a['order'] for a in hh if a['source']==x['source'] and int(a['start'])==x['start'] and a['pos']=='0')))
            if not x['source']:assert not hh
        table.append([i,x['method'],x['source'] or '-',x['length'],p['rule'],p['length'],p['predicted'],int(blind),','.join(b[0]),','.join(b[1])])
    write('assessment.tsv',table,'id method reference size predicted_rule length known24 correct_blind any_after extra_after')
    assert all(r[7] or r[8] for r in table)
    assert all(r[8] or r[9] for r in table if r[2]!='-')
    print('Blind correct with negatives',sum(r[7] for r in table))
if __name__=='__main__':
    for name in ('trial','ZL','IT','shuffle'):run(name)
    score()
