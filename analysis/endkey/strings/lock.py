"""The final segment of f66r and a transfer check under the expanded spelling list."""
from spelling import *
from more_on_f66 import ADD,TEST,SIMPLE,RICH
from transfer import corpus,render
from unbounded import SIX,tokens
def candidates(bank,k,reverse,w):
    arg={**k,'t':'|'}
    l,r=render(w,arg,reverse).split('|')
    assert l and r
    vals={x[len(l):-len(r)] for x in bank if len(x)>len(l)+len(r) and x.startswith(l) and x.endswith(r)}
    return {s[::-1] for s in vals} if reverse else vals
def main():
    c=banks()
    bank=expand(c)
    source=list(csv.DictReader((B/'spelling_keys.tsv').open(),delimiter='\t'))
    data=dict(corpus())
    external=data['strict']
    outs=[];rows=[];ts=[];add_ar=[];bad=[];ident=[]
    unknown=sorted({''.join(w) for w in original() if set(w)<=set(SIG+['t']) and len(w)>=4})
    obs=Counter(''.join(w) for w in original())
    effective=0
    for r in source:
        if r['expansion']!='e_ci' or int(r['matches16'])!=16:continue
        k={s:r[s] for s in SIG}
        k['X']=k['o']
        rev=bool(int(r['reverse']))
        label=('rev' if rev else 'dir')+str(len(rows)+1)
        assert all(render(w,k,rev) in bank for w in ORDER+LOCAL)
        fixed={w:candidates(bank,k,rev,w) for w in ADD}
        common=set.intersection(*fixed.values())
        for word,v in fixed.items():
            ts.append([label,word,len(v),int(k['k'] in v),','.join(sorted(v)[:12])])
        # Use the full 7 uncontroversial-by-letter word forms for diagnostics.
        t7=set.intersection(*(fixed[w] for w in ADD[:-1]))
        assert t7=={k['k']}
        k['t']=k['k']
        all24=ORDER+LOCAL+ADD
        vals=[render(w,k,rev) for w in all24]
        for w,v in zip(all24,vals):outs.append([label,w,v,int(v in c),int(v in bank)])
        assert set(w for w,x in zip(all24,vals) if x not in bank)==({'qoteeod'} if rev else set())
        study=[]
        for s in ['open56','strict','ZL','IT']:
            test=data[s]
            guessed={w:render(w,k,rev) for w in test}
            hit=[w for w,x in guessed.items() if x in bank]
            study.extend([len(test),len(hit),len({guessed[w] for w in hit}),sum(test[w] for w in hit)])
        vals24=len(set(vals))
        rows.append([label,int(rev),*[r[s] for s in SIG],sum(w in bank for w in vals),vals24,len(common),*study])
        if not common:continue
        effective+=1
        q,o,h=k['q'],k['o'],k['k']
        # Direct only: the same ar / aiin must extend qok, ok, and qokeed.
        assert not rev
        def after(prefix):
            return {w[len(prefix):] for w in bank if len(w)>=len(prefix)+2 and w.startswith(prefix)}
        ar=after(q+o+h);extra=after(q+o+h+k['ee']+k['d']);ok=after(o+h)
        co=ar&extra&ok
        pairs=[(s,r) for s in sorted(co) for r in sorted(ar&ok) if s[0]==r[0] and s!=r]
        add_ar.append([label,len(ar),len(ar&extra),len(co),len(pairs),','.join(sorted(co)[:12])])
        if pairs:
            a,i=pairs[0]
            arg={**k,'a':a[0],'r':a[1:],'iin':i[1:]}
            long=all24+['qokar','qokeedar','qotar','okar','okaiin','qotaiin']
            assert all(render(w,arg) in bank for w in long)
            ident.extend([[label,w,render(w,arg)] for w in long])
        bad.append({w for w in unknown if render(w,k) not in bank})
    assert effective==3
    misses=sorted(set.intersection(*bad),key=lambda w:(-obs[w],w))
    print('24 rows',rows,flush=True)
    print('forecasts failing for all 3',len(misses),[(x,obs[x]) for x in misses[:12]])
    print('more endings',add_ar)
    write('lock.tsv','key reverse '+' '.join(SIG)+' covered24 readings24 T_complete '+' '.join(n+'_'+s for n in ['open56','strict','ZL','IT'] for s in ['types','hits','different','token_hits']),rows)
    write('lock_reads.tsv','key word reading union expanded',outs)
    write('t_options.tsv','key word n allows_k first12',ts)
    write('lock_ar.tsv','key qokar extra_qokeedar extra_okar shared_a first12',add_ar)
    write('lock_examples.tsv','key word reading',ident)
    write('lock_misses.tsv','word occurrences',[[w,obs[w]] for w in misses])
if __name__=='__main__':main()
