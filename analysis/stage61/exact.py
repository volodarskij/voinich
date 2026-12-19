"""Lossless sparse enumeration for up to one symbol misreading in a word cipher."""
from collections import Counter,defaultdict
import csv, json, random
import numpy as np
from corpus61 import BASE,OUT,save,control,historic,stream,book
from identify import Index,links,identify,forecast

def masks(q):
    eq=list(links(q))
    # Three disjoint constraints. A bad position can spoil at most one.
    distinct={}
    for i,j in eq: distinct.setdefault(q[j],(i,j))
    return eq,list(distinct.values())[:3]

def costs(q,p):
    groups=defaultdict(Counter)
    for x,y in zip(q,p):
        if x:groups[x][y]+=1
    return sum(sum(c.values())-max(c.values()) for c in groups.values())

def search(ix,q,eq,three):
    assert len(three)==3
    a=ix.a
    (u,v),(s,t),(h,k)=three
    # Positions satisfying first constraint plus positions satisfying second
    # but not first. An eligible offset must also satisfy a second constraint.
    for i,j,flip in [(u,v,False),(s,t,True)]:
        starts=ix.pos[j-i]; z=starts[np.searchsorted(starts,i):]-i
        z=z[ix.end[z]-z>=len(q)]
        if flip: z=z[(a[z+u]!=a[z+v]) & (a[z+h]==a[z+k])]
        else: z=z[(a[z+s]==a[z+t]) | (a[z+h]==a[z+k])]
        # One bad observation spoils at most two successive links.
        mism=np.zeros(len(z),dtype=np.int16)
        for i2,j2 in eq:
            if len(z)==0: break
            mism+=a[z+i2]!=a[z+j2]
            if len(z)>8:
                ok=mism<=2
                z=z[ok];mism=mism[ok]
        for offset in z[mism<=2]:
            c=costs(q,a[offset:offset+len(q)])
            if c<=1: yield *ix.where(offset),c

def calibrate(ix):
    rng=random.Random(6108)
    rows=[]
    for name,p in ix.lib.items():
        if len(p)<128: continue
        for trial in range(10):
            off=rng.randrange(len(p)-127)
            part=p[off:off+128]
            ids={w:'x'+str(i) for i,w in enumerate(dict.fromkeys(part))}
            coded=[ids[w] for w in part]
            r=identify(ix,coded,96)
            q=coded[:64]; eq,three=masks(q)
            eligible=len(eq)>=6 and len(three)>=3
            found=found1=False
            if eligible:
                found=(name,off,0) in set(search(ix,q,eq,three))
                assert found
                # Corrupt a singleton into a *different*, already repeated code.
                # This forces a genuine disagreement in the inverse dictionary.
                single=next((i for i,x in enumerate(q) if q.count(x)==1),None)
                if single is not None:
                    q[single]=q[eq[0][1]]
                    eq1,tri1=masks(q)
                    found1=(name,off,1) in set(search(ix,q,eq1,tri1))
                    assert found1
            right=r['source']==name and r['start']==off
            rows.append(dict(name=name,offset=off,eligible=int(eligible),found=int(found),found1=int(found1),rank1=int(right),
                         accepted=int(r['accept']),true_transfer=int(right and r['transfer']),false_transfer=int(not right and r['transfer'])))
    save('calibration.tsv',rows)
    print('calibration',len(rows),{k:sum(r[k] for r in rows) for k in list(rows[0])[2:]},flush=True)

def scan(ix,bank,v):
    rows=[];hits=[]; cover=[]
    fields='bank v page i locus end links types source start errors'.split()
    nstart=sum(max(0,len(p)-63) for p in ix.lib.values())
    for name,lines in book(v).items():
        a,where=stream(lines)
        cnt=Counter(); covered=set()
        for i in range(len(a)-63):
            q=a[i:i+64]
            eq,three=masks(q)
            cnt['total']+=1
            if len(eq)<6 or len(three)<3:continue
            cnt['eligible']+=1
            covered.update(range(i,i+64))
            for src,off,c in search(ix,q,eq,three):
                cnt['one' if c else 'exact']+=1
                hits.append(dict(zip(fields,[bank,v,name,i,where[i],where[i+63],len(eq),len({q[j] for _,j in eq}),src,off,c])))
        rows.append(dict(bank=bank,v=v,page=name,words=len(a),covered=len(covered),windows=cnt['total'],
                         eligible=cnt['eligible'],comparisons=cnt['eligible']*nstart,exact=cnt['exact'],one=cnt['one']))
    print(bank,v,{k:sum(r[k] for r in rows) for k in list(rows[0])[3:]},flush=True)
    save('hits_'+bank+'_'+v+'.tsv',hits,fields)
    return rows

def assess():
    key={x['id']:x for x in json.loads((BASE/'trial/truth.json').read_text())}
    rows=[]
    for pred in csv.DictReader((OUT/'blind.tsv').open(),delimiter='\t'):
        a=key[pred['id']]
        right=bool(a['source'] and a['source']==pred['source'] and a['start']==int(pred['start']))
        rows.append(dict(**pred,method=a['method'],true_source=a['source'],true_start=a['start'],located=int(right),
                         validated=int(right and pred['accept']=='1'),false_positive=int(not right and pred['accept']=='1')))
    save('assessment.tsv',rows)

if __name__=='__main__':
    assess()
    allrows=[]
    for label,lib in [('historic',historic()),('ref',control())]:
        ix=Index(lib,96)
        if label=='historic':calibrate(ix)
        for version in ('ZL','IT','ZL+'):
            allrows.extend(scan(ix,label,version))
    save('coverage.tsv',allrows)
