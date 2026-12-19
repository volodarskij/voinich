from pathlib import Path
import csv,sys,json
from collections import defaultdict
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage35'))
from iv import read
def save(name,cols,rows):
    with (D/(name+'.tsv')).open('w') as f:
        out=csv.writer(f,delimiter='\t')
        out.writerow(cols.split());out.writerows(rows)

pages=defaultdict(list);scores=[];lag=[]
for book in ('ZL','IT'):
    with (D.parent/'modifiers'/(book+'.tsv')).open() as f:
        events=list(csv.DictReader(f,delimiter='\t'))
    lookup=defaultdict(dict)
    for e in events:lookup[e['page'],int(e['line'])][int(e['word'])]=e
    rows=[];prev=None;last={};samples=[];prior=None;triples=[]
    for r in read(book):
        if r.kind not in ('P0','P1') or r.lang not in ('A','B'):
            prev=None;continue
        connected=bool(prev and prev.p==r.p and prev.line+1==r.line and not prev.end and not r.start)
        cur=lookup.pop((r.p,r.line),{})
        raw=[w or '?' for w in r.words]; norm=raw.copy()
        code=['.']*len(raw);bits='';types='';errors=''
        for i,e in cur.items():
            b=int(e['bit']);k=e['kind']
            norm[i-1]=e['base']
            code[i-1]=k if b else k.lower()
            bits+=str(b);types+=k
            errors+=str(b^int(float(e['pBase'])>=.5))
        code=''.join(code)
        recovered=[(c.lower() if c in 'QD' else '')+w for c,w in zip(code,norm)]
        assert recovered==raw
        packed=''.join(dict(q='00',Q='01',d='10',D='11')[c] for c in code if c!='.')
        assert packed[1::2]==bits
        mask=''.join(str(int(c!='.')) for c in code)
        rows.append([r.q,r.lang,r.p,r.line,int(connected),' '.join(raw),' '.join(norm),code,mask,types,bits,packed,errors])
        pages[book+' '+r.p].append([r.line,connected,raw,code,bits,packed,errors,norm])
        if connected and last and cur:
            def residual(e):return float(e['R'])
            avg=np.mean([residual(e) for e in last.values()])
            for j,(i,e) in enumerate(cur.items()):
                def centered(h):
                    return residual(h)-avg if h else 0
                rank=list(last.values())
                if prior is not None:triples.append((r.q,int(e["bit"]),float(e["pBase"]),avg,prior))
                samples.append([r.q,int(e['bit']),float(e['pBase']),avg,
                   centered(last.get(i)),centered(last.get(i+len(prev.words)-len(raw))),
                   centered(rank[j] if j<len(rank) else None),
                   centered(rank[j-len(cur)] if len(cur)-j<=len(rank) else None),
                   centered(last.get(len(prev.words)+1-i))])
        prior=avg if connected and last and cur else None
        prev=r;last=cur
    assert not lookup and sum(len(r[10]) for r in rows)==len(events)
    save(book,'quire lang page line linked original bases code mask type bits packed errors',rows)
    qs=np.array([s[0] for s in samples])
    y,p,avg,*offsets=np.array([s[1:] for s in samples]).T
    logit=np.log(p/(1-p))
    def cost(z):return (np.logaddexp(0,z)-y*z)/np.log(2)
    for weight in (.5,.25,1):
        base=logit+weight*avg
        for label,dx in zip(['mean','left','right','rank','reverseRank','mirror'],[avg,*offsets]):
            start=logit if label=='mean' else base
            gain=cost(start)-cost(start+weight*dx)
            a=np.array([[gain[qs==q].sum(),sum(qs==q)] for q in sorted(set(qs))])
            b=a[np.random.default_rng(60).integers(len(a),size=(4000,len(a)))].sum(1)
            scores.append([book,label,weight,len(y),np.count_nonzero(dx),*np.round([gain.mean(),*np.quantile(b[:,0]/b[:,1],[.025,.975])],6)])
    qs=np.array([s[0] for s in triples])
    y,p,m1,m2=np.array([s[1:] for s in triples]).T
    l=np.log(p/(1-p))
    for label,z in [('one',m1),('two',m2),('oneVersusTwo',None)]:
        g=cost(l)-cost(l+.5*z) if z is not None else cost(l+.5*m2)-cost(l+.5*m1)
        a=np.array([[g[qs==q].sum(),sum(qs==q)] for q in sorted(set(qs))])
        b=a[np.random.default_rng(60).integers(len(a),size=(4000,len(a)))].sum(1)
        lag.append([book,label,len(g),*np.round([g.mean(),*np.quantile(b[:,0]/b[:,1],[.025,.975])],6)])
save('lag','book rule N gain low high',lag)
save('scores','book rule weight N changed gain low high',scores)
(D/'viewer.html').write_text((D/'template.html').read_text().replace('DATA_HERE',json.dumps(pages)))
