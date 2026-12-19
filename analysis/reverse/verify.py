"""Audit the cross-fitted tables, the transfer probes and deterministic text export."""
from report import *
import hashlib,gzip,base64,re
from itertools import product
def near(x,y):
    if abs(float(x)-float(y))>1.e-7:raise ValueError((x,y))
def audit():
    sign=np.array(list(product([-1,1],repeat=16)),np.int8)
    for ed in ['ZL','IT']:
        ps=pages(ed)
        groups={p['q'] for p in ps}
        observed=actual(ps)
        n=sum(bool(w) for line in observed.values() for words in line for w in words)
        assert len(groups)==16 and n=={'ZL':33083,'IT':33354}[ed]
        checks=0
        for model in EXPS:
            digests=set()
            orig=observed
            for seed in range(1 if model=='real' else 6):
                b=orig if model=='real' else read_book(ed,model,seed)
                validate(layout(ps),b)
                digests.add(hashlib.sha256(json.dumps(b).encode()).digest())
                if model in ['sheet','scramble','row']:
                    for key,v in b.items():
                        assert Counter(sum(v,[]))==Counter(sum(orig[key],[]))
                        if model=='row':assert all(sorted(a)==sorted(c) for a,c in zip(v,orig[key]))
                checks+=1
            assert len(digests)==(1 if model=='real' else 6)
            measured=rows(f'probes/{ed}/{model}.tsv')
            for task in ('kt','prefix'):
                agg=next(r for r in rows('memory.tsv') if (r['ed'],r['model'],r['task'])==(ed,model,task))
                gains=[]
                for s in range(len(digests)):
                    group=[r for r in measured if r['task']==task and int(r['seed'])==s]
                    units=[r for r in group if r['q']!='all']
                    total=next(r for r in group if r['q']=='all')
                    nn=sum(int(r['n']) for r in units)
                    assert nn==int(total['n'])
                    for c in ('line','paragraph','page'):
                        near(sum(float(r[c])*int(r['n']) for r in units)/nn,total[c])
                    gains.append(float(total['line'])-float(total['paragraph']))
                    near(gains[-1],total['paragraph_gain'])
                near(min(gains),agg['low']);near(max(gains),agg['high']);near(np.mean(gains),agg['gain'])
                if model=='real':
                    original=next(r for r in rows(f'../memory/sequence/{ed}/contrasts.tsv') if
                                  r['task']==task and r['first']=='ensemble_line' and r['second']=='ensemble_paragraph')
                    near(original['gain'],agg['gain'])
        forecasts=rows(f'engine/{ed}/forecasts.tsv')
        assert len(forecasts)==n
        losses={m:Counter() for m in ['lex','page','full','copy','letters']}
        for row in forecasts:
            for m,save in losses.items():save[row['q']]-=math.log2(float(row[m]))
        for m in losses:
            agg=next(r for r in rows('loss.tsv') if r['ed']==ed and r['model']==m)
            near(agg['bperword'],sum(losses[m].values())/n)
        for ref in ('lex','page','copy'):
            v=np.array([losses[ref][q]-losses['full'][q] for q in sorted(groups)])
            r=next(r for r in rows('contrasts.tsv') if r['ed']==ed and r['reference']==ref and r['alternative']=='full')
            near(v.sum()/n,r['gain'])
            near((abs(sign@v)>=abs(v.sum())-1.e-8).mean(),r['p'])
        print(ed,checks,'text grids, losses and transfer tables verified')
    from viewer import data
    text=(ROOT.parents[1]/'Войнич_генератор.html').read_text()
    raw=re.search(r"atob\('([0-9A-Za-z+/=]+)'\)",text)[1]
    decoded=json.loads(gzip.decompress(base64.b64decode(raw)))
    for ed in ['ZL','IT']:assert decoded[ed]==data(ed)
    assert decoded['free']==json.loads((ROOT/'free/book.json').read_text())
    print('Embedded books and data match exported tables')
if __name__=='__main__':audit()
