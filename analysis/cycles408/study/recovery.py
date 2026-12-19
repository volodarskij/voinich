"""Positive controls for TRANSFER. Generate then read without the true mapping.
One known token per class. Score every spelling of both withheld answers.
"""
from corpus import *
import random
from ambiguity import ABC,titles,minimal
from transfer import learn,preparebook,fill

def skeleton(kind,rng):
    if kind=='dense':
        chars='adefilkmnopqrtyvxz'
        bank=list(chars[:14])+[x+y for x in chars[14:] for y in chars][:55]
        left=bank[:];right=bank[:];active=14
        for seq in [left,right]:
            temp=seq[:active];rng.shuffle(temp);seq[:active]=temp
    else:
        pairs=minimal().values()
        left,right=[sorted({row[d] for row in pairs}) for d in [0,1]]
        rng.shuffle(left);rng.shuffle(right);active=69
    assert len({x+y for x in left for y in right})==69*69
    assert all(glyphs(x)+glyphs(y)==glyphs(x+y) for x in left for y in right)
    return (left,right),active

def assign_true(parts,title,rng):
    true=[]
    for j in (0,1):
        anchors=[word[j] for word in title.split()]
        remain=list((Counter(ABC*3)-Counter(anchors)).elements())
        rng.shuffle(remain)
        true.append(dict(zip(parts[j],anchors+remain,strict=True)))
    return true

def fabricate(kind,title,rng):
    parts,active=skeleton(kind,rng)
    true=assign_true(parts,title,rng)
    words=title.split()
    targets={k:words[k][:2] for k in (1,2)}
    allowed=[(x,y) for x in parts[0][:active] for y in parts[1][:active]
             if true[0][x]+true[1][y] not in targets.values()]
    starts=[(parts[0][j],parts[1][j]) for j in range(10)]
    assert len(set(starts))==10
    allowed=[p for p in allowed if p not in starts]
    extra=rng.sample(allowed,145)
    filler=extra+rng.choices(extra,k=21)
    rng.shuffle(filler)
    heldout='f71r','f71v'
    d=groups()['agree']
    counts=Counter(pg(a) for a in d if pg(a) not in heldout)
    pages=[p for p in SIG if p in counts];assert len(pages)==10
    pool={}
    for i,p in enumerate(pages):
        for j in range(1,counts[p]+1):
            x,y=starts[i] if j==1 else filler.pop()
            pool[f'{p}.{j}']=x+y
    assert len(pool)==176 and len(set(pool.values()))==155 and not filler
    return pool,pages,parts,starts,true,targets

def reader(pool,pages,title):
    # No data file or true map is read or proposed in this function.
    scores,cuts,chosen=learn(pool,set(pool),pages)
    assert all(chosen[p]==p+'.1' for p in pages)
    config=preparebook(cuts,pool,chosen,title)
    maps=fill(config)
    return scores,cuts,maps
def invert(maps):
    out={x+y:(x,y,a+b) for x,a in maps[0].items() for y,b in maps[1].items()}
    assert len(out)==len(maps[0])*len(maps[1])
    return out
def analyze(kind,tg,title,rng,stored=None):
    pool,pages,parts,starts,true,targets=fabricate(kind,title,rng)
    if stored is None:scores,cuts,maps=reader(pool,pages,title)
    else:
        cuts={glyphs(r['raw']):(glyphs(r['left']),glyphs(r['right'])) for r in stored if r['kind']==kind and r['list']==tg}
        assert set(cuts)==set(glyphs(x) for x in pool.values())
        chosen={p:p+'.1' for p in pages}
        maps=fill(preparebook(cuts,pool,chosen,title))
    solution=invert(maps)
    ref=invert([{glyphs(k):v for k,v in m.items()} for m in true])
    assert len(ref)==4761
    perfect={k:v[:2] for k,v in ref.items()}
    oracle=invert(fill(preparebook(perfect,pool,{p:p+'.1' for p in pages},title)))
    assert all((v[0]+v[1])==w for w,v in ref.items())
    used=Counter(glyphs(x) for x in pool.values())
    rightcuts=sum(n for w,n in used.items() if cuts[w]==perfect[w])
    rows=[];training=[]
    for q,raw in pool.items():
        w=glyphs(raw)
        x,y,a=ref[w];u,v,b=solution[w]
        training.append((kind,tg,q,raw,eva(x),eva(y),a,eva(u),eva(v),b))
    for k,target in targets.items():
        for w,(x,y,actual) in ref.items():
            if actual!=target:continue
            u,v,result=solution.get(w,('','',''))
            pinned=sum(eva(piece) in parts[j][:10] for j,piece in enumerate([x,y]))
            repeat=int(w in used)
            assert repeat==int((eva(x),eva(y)) in starts)
            test='repeat' if repeat else ('recombine' if pinned==2 else 'new_cell')
            clear=oracle[w][2]
            rows.append((kind,tg,k,target,eva(w),test,pinned,eva(x),eva(y),eva(u),eva(v),result,int(bool(result)),int(x==u and y==v),int(actual==result),clear,int(actual==clear),int(actual==target)))
    assert len(rows)==18 and sum(r[5]=='repeat' for r in rows)==(2 if tg=="signs" else 3)
    summaries=[]
    for test in ('repeat','recombine','new_cell','all'):
        tests=[v for v in rows if test in [v[5],'all']]
        summaries.append((kind,tg,test,len(maps[0]),len(maps[1]),rightcuts,len(tests),*(sum(r[i] for r in tests) for i in [12,13,14,16,17])))
    return training,rows,summaries

def experiment(stored=None):
    rng=random.Random(904090)
    training=[];rows=[];results=[]
    for kind in ('dense','shaped'):
        for name,title in zip(['signs','months'],titles):
            a,b,c=analyze(kind,name,title,rng,stored)
            if stored is None:print(*c,sep='\n',flush=True)
            training+=a;rows+=b;results+=c
    return training,rows,results
def run():
    training,rows,results=experiment()
    table('recovery_train.tsv','kind list entry raw trueL trueR correct left right guess',training)
    table('recovery_tests.tsv','kind list class target raw condition known trueL trueR left right guess parsed true_cut right_answer oracle oracle_right full_key_right',rows)
    table('recovery.tsv','kind list condition sizeL sizeR correct_train_cuts cases read correct_cut right_answer true_cuts_alphabetic full_key',results)
if __name__=='__main__':run()
