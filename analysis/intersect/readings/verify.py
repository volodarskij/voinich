"""Known plaintext recovery, small exact cross-check, and seventh-folio test."""
from report import *
import random,itertools

def positive():
    records=[]
    for unit,cat,pos,lenrow in [('word','Vulgata',77186,20),('word','Hebrew',257456,20),
                                ('letter','Dante',325178,16),('letter','Latin',1312414,16)]:
        c=Corpus(unit,cat)
        for d in (1,-1):
            locs=[f'f{x}r.1' for x in range(1,5)]
            starts=[pos+j*lenrow for j in range(4)]
            ids=list(range(4*lenrow));random.Random(2081).shuffle(ids)
            key={}
            rows={k:[key.setdefault(z,'v'+str(ids[len(key)])) for z in c.s[p:p+lenrow][::d]] for k,p in zip(locs,starts)}
            q=tuple(locs[:3]);assert q in triangles(rows)
            count=constraints(rows,q)
            assert count>=(16 if unit=='letter' else 12)
            line=engine(unit,cat,d,query(rows,[q]),cap=20000).split()
            nh=int(line[8]);assert nh<=20000
            hits=list(zip(*[iter(map(int,line[9:]))]*3))
            assert tuple(starts[:3]) in hits
            h=locs[-1];k=c.mapping(rows,q,starts[:3],d)
            tested=c.batch([c.check(rows,q,starts[:3],d,k,h)])
            total,at=tested[0]
            assert total>0 and all(k[x]==y for x,y in zip(rows[h],c.s[starts[-1]:starts[-1]+lenrow][::d]) if x in k)
            assert at==starts[-1] or total>1
            doc,base,_=c.where(pos,lenrow)
            records.append((unit,cat,d,doc,base,lenrow,count,nh,sum(x in k for x in rows[h]),total,int(at==starts[-1])))
    tsv('positive.tsv','unit collection direction source start row_size constraints train_hits known_fourth matches_fourth first_is_correct',records)

def brute():
    rng=random.Random(938)
    fn=T/'toy.test.bin'
    q=('a','b','c')
    for run in range(40):
        seq=[rng.randint(1,4)for _ in range(25)]
        seq[12]=0
        np.array(seq,dtype='i4').tofile(fn)
        rows={}
        for name in q:
            w=list('abc')+rng.choices('abcd',k=2);rng.shuffle(w)
            assert repeats(w)>=1;rows[name]=w
        for direction in (1,-1):
            result=list(map(int,engine('toy','test',direction,query(rows,[q]),cap=20000).split()))
            actual=set(zip(*[iter(result[9:])]*3));expected=set()
            for locs in itertools.permutations(range(21),3):
                if any(abs(a-b)<5 for a,b in combinations(locs,2)):continue
                values=sum((seq[p:p+5][::direction]for p in locs),[])
                if 0 in values:continue
                key={}
                if all(key.setdefault(x,t)==t for x,t in zip(sum((rows[n]for n in q),[]),values)):
                    expected.add(locs)
            assert actual==expected and result[8]==len(expected)
    print('Brute force OK: 80 comparisons')

def seventh():
    rows,_,_=pickle.loads((T/'ZL.pkl').read_bytes())
    meta=next(r for r in csv.DictReader(open('tested.tsv'),delimiter='\t') if r['version']=='ZL' and r['status']=='pass_3')
    assert meta['key_id']=='K000296'
    c=Corpus('letter',meta['collection']);d=int(meta['direction'])
    q=tuple(meta[f'locus{j}']for j in range(1,4));p=[int(meta[f'offset{j}'])for j in range(1,4)]
    k=c.mapping(rows,q,p,d)
    hs=holds(rows)(q)
    dates=c.batch([c.check(rows,q,p,d,k,h)for h in hs])
    assert all(n==1 for n,z in dates)
    q=q+tuple(hs);p=p+[z for n,z in dates]
    assert all(a+len(rows[name])<=b or b+len(rows[other])<=a for (a,name),(b,other) in combinations(zip(p,q),2))
    k=c.mapping(rows,q,p,d)
    hs=holds(rows)(q)
    outcome=[]
    for name in hs:
        w=rows[name]
        # All six witness spans are excluded in the scan, including original three.
        known=[(i,k[x])for i,x in enumerate(w[::d])if x in k]
        x=c.s;n=len(w);ok=np.ones(len(x)-n+1,dtype=bool)
        for i,t in known:ok&=x[i:i+len(ok)]==t
        for a,b in zip(p,q):ok[max(0,a-n+1):a+len(rows[b])]=False
        found=[]
        for a in np.flatnonzero(ok):
            v=x[a:a+n].tolist();local=k.copy()
            if 0 not in v and all(local.setdefault(t,b)==b for t,b in zip(w,v[::d])):found.append(a)
        outcome.append((meta['key_id'],len(k),name,' '.join(w),' '.join(c.ids[k[t]] if t in k else '_' for t in w),len(known),len(found)))
    tsv('extension.tsv','key_id fixed_types locus eva predictions n_known matches',outcome)

if __name__=='__main__':positive();brute();seventh()
