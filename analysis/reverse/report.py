"""Loss of real words versus statistics that emerge when models consume their own output."""
import csv,math
from collections import Counter,defaultdict
import numpy as np
from corpus import *
from engine.mix import rule
GEN=['latent','letters','lex','copy','page','full','neural','feedback','layers','tempered']
CTR=['row','sheet','scramble','group']
EXPS=['real']+GEN+CTR
def rows(path):
    with (ROOT/path).open() as f:return list(csv.DictReader(f,delimiter='\t'))
def trials(v,n):
    x=np.array([0.])
    for d in v:x=np.r_[x+d,x-d]
    return dict(gain=v.sum()/n.sum(),wins=int((v>0).sum()),p=(abs(x)>=abs(v.sum())-1.e-9).mean(),
        omit_min=min((v.sum()-v)/(n.sum()-n)))
def losses(ed,ps):
    raw=rows(f'engine/{ed}/loss.tsv')+rows('latent/loss.tsv')+rows('neural/loss.tsv')+rows(f'feedback/{ed}_loss.tsv')+rows(f'tempered/{ed}_loss.tsv')
    costs={(r['model'],r['q']):r for r in raw if r['ed']==ed}
    q=sorted(set(''.join(FOLDS)))
    n=np.array([sum(1 for p in ps if p['q']==u for r in p['lines'] for w in r['words'] if w) for u in q])
    bits={}
    summary=[]
    for m in GEN:
        assert all(int(costs[m,u]['n'])==k for u,k in zip(q,n))
        bits[m]=np.array([float(costs[m,u]['bits']) for u in q])
        summary.append(dict(ed=ed,model=m,n=n.sum(),bits=bits[m].sum(),bperword=bits[m].sum()/n.sum(),
                    equal_quire=np.mean(bits[m]/n)))
    rec=[]
    for ref,alt in [('lex','full'),('copy','full'),('page','full'),('lex','page'),('lex','copy'),
                  ('full','neural'),('neural','feedback'),('neural','layers'),('feedback','layers'),('feedback','tempered'),('neural','tempered')]:
        rec.append(dict(ed=ed,reference=ref,alternative=alt,primary=int(ed=='ZL' and alt=='full'),**trials(bits[ref]-bits[alt],n)))
    return summary,rec

def quantitative(ed,model,s,book,ps,vocab):
    validate(ps,book)
    pagecount=[]
    pairs=[]
    allwords=[]
    first=[[],[]]
    tail=[[],[]]
    unknown=0
    five=fivecopy=0
    for p in ps:
        seen=[]
        training,grams=vocab[p['q']]
        for row,line in zip(p['lines'],book[p['id']]):
            for j,w in enumerate(line):
                if not w:continue
                unknown+=w not in training
                seen.append(w)
                if j==0:first[int(row['head'])].append(w[0] in 'pf')
                if j:tail[int(j==len(line)-1)].append(w[-1]=='m')
                if j and line[j-1]:pairs.append((line[j-1],w))
                if j>=4 and all(line[j-4:j]):
                    five+=1
                    fivecopy+=tuple(line[j-4:j+1]) in grams
        pagecount.append(Counter(seen))
        allwords.extend(seen)
    freq=Counter(allwords)
    n=len(allwords)
    # Share of all unordered pairs on one page that have the same surface form.
    mass=sum(sum(x*(x-1) for x in ct.values()) for ct in pagecount)
    possible=sum(sum(ct.values())*(sum(ct.values())-1) for ct in pagecount)
    heads=[100*np.mean(v) for v in first]
    end=[100*np.mean(v) for v in tail]
    return dict(ed=ed,model=model,seed=s,n=n,length=sum(map(len,allwords))/n,types=len(freq),
       hapax=100*sum(c==1 for c in freq.values())/len(freq),adjacent=100*sum(x==y for x,y in pairs)/len(pairs),
       edit=100*sum(rule(x,y) is not None for x,y in pairs)/len(pairs),local_pair=100*mass/possible,
       page_types=100*np.mean([len(c)/sum(c.values()) for c in pagecount]),
       pf_delta=heads[1]-heads[0],m_delta=end[1]-end[0],repeated_pair=100*(1-len(set(pairs))/len(pairs)),
       unseen=100*unknown/n,long_copy=fivecopy,long_windows=five)
def lexicon(ps):
    result={}
    for fold in FOLDS:
        lines=[r['words'] for p in ps if p['q'] not in fold for r in p['lines']]
        training={w for r in lines for w in r if w}
        grams={tuple(r[i:i+5]) for r in lines for i in range(len(r)-4) if all(r[i:i+5])}
        for q in fold:result[q]=(training,grams)
    return result
def summarize():
    metrics=[]; losses_all=[]; comparisons=[]; probes=[]; profile=[]; tested=[]
    for ed in ['ZL','IT']:
        ps=pages(ed)
        vocab=lexicon(ps)
        l,c=losses(ed,ps)
        losses_all+=l
        comparisons+=c
        targets={}
        for m in EXPS:
            records=[]
            probe=rows(f'probes/{ed}/{m}.tsv')
            for seed in range(1 if m=='real' else 6):
                b=actual(ps) if m=='real' else read_book(ed,m,seed)
                records.append(quantitative(ed,m,seed,b,ps,vocab))
            metrics+=records
            means={key:np.mean([r[key] for r in records]) for key in list(records[0])[3:]}
            profile.append(dict(ed=ed,model=m,**means))
            for task in ('prefix','kt'):
                sub=[r for r in probe if r['task']==task and r['q']=='all']
                assert len(sub)==len(records)
                gain=[float(r['paragraph_gain']) for r in sub]
                if m=='real':targets[task]=gain[0]
                v=np.mean(gain)
                probes.append(dict(ed=ed,model=m,task=task,n=np.mean([int(r['n']) for r in sub]),gain=v,
                    low=min(gain),high=max(gain),ratio=v/targets[task],near=int(abs(v/targets[task]-1)<=.25),
                    page_gain=np.mean([float(r['page_gain']) for r in sub])))
        for first,second in [('sheet','row'),('group','sheet'),('full','real'),('neural','real'),('layers','real'),('feedback','real'),('tempered','real')]:
            for task in ('prefix','kt'):
                def effect(model):
                    d=defaultdict(list)
                    for r in rows(f'probes/{ed}/{model}.tsv'):
                        if r['task']==task and r['q']!='all':d[r['q']].append((float(r['paragraph_gain']),int(r['n'])))
                    return {k:np.average([v for v,n in pairs],weights=[n for v,n in pairs]) for k,pairs in d.items()}
                a,b=effect(first),effect(second)
                unit={r['q']:int(r['n']) for r in rows(f'probes/{ed}/real.tsv') if r['task']==task and r['q']!='all'}
                q=sorted(set(a)&set(b)&set(unit))
                ns=np.array([unit[u] for u in q])
                tested.append(dict(ed=ed,task=task,first=first,second=second,quires=len(q),
                      **trials(ns*np.array([b[u]-a[u] for u in q]),ns)))
    for name,data in [('loss',losses_all),('contrasts',comparisons),('metrics',metrics),('profile',profile),
                      ('memory',probes),('memory_paired',tested)]:
        write(ROOT/(name+'.tsv'),data)
if __name__=='__main__':summarize()
