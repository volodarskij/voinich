"""Predefined masks at the seven marked positions. No free permutation of names."""
from location import *
from itertools import product,combinations
from functools import lru_cache
from collections import Counter
SIGNS='Aries Taurus Gemini Cancer Leo Virgo Libra Scorpio Sagittarius Capricorn Aquarius Pisces'.split()
names=dict(zip('SLVmMJT','Sol Luna Venus Mercurius Mars Iuppiter Saturnus'.split()))
home='MVmLSmVMJTTJ'
exalt='SL-J-mT--M-V'
solar='----SSSSSS--'
long='*-*-*-**-*-*'
translation=lambda s,d:s[d:]+s[:d]
def orient(source,offset,d):
    return ''.join(source[(offset+i*d)%len(source)] for i in range(len(source)))
def mask(code):
    return ''.join(str(int(c!='-')) for c in code)
def one_each(order,copy=0):
    if copy:
        seen=set();out=''
        for c in order:
            out+='-' if c in seen else c
            seen.add(c)
        yield out
    else:
        chips=list(dict.fromkeys(order))
        for choices in product(*[[i for i,x in enumerate(order) if x==c] for c in chips]):
            yield ''.join(c if i in choices else '-' for i,c in enumerate(order))
@lru_cache(None)
def patterns(e):
    v=[]
    for source in (['houses','first','raised','falls','long','week'] if e==7 else ['family','solar','half','swapped']):
        for off,d in product(range(12),(1,-1)):
            if source=='houses':orders=one_each(orient(home,off,d))
            if source=='first':orders=one_each(orient(home,off,d),1)
            if source=='raised':orders=[orient(exalt,off,d)]
            if source=='falls':orders=[orient(translation(exalt,6),off,d)]
            if source=='long':orders=[orient(long,off,d)]
            if source=='week':orders=one_each('123456712345' if d==1 else '543217654321')
            if source=='family':orders=[orient('a-'*6,off,d)]
            if source=='solar':orders=[orient(solar,off,d)]
            if source=='half':orders=[orient('*'*6+'-'*6,off,d)]
            if source=='swapped':orders=[orient('a-a-a--aa-a-',off,d)]
            for z in orders:
                # The first-occurrence model fixes a cut at sector one.
                # Rotating the weekday names leaves the same set of masks.
                if source=='week' and off>0:continue
                v.append([source,off+1,d,z,mask(z)])
    return v
def observations():
    t=rows('faces')
    return ''.join('1' if int(z['caption']) else '0' for z in t),''.join(z['red'] for z in t)
def distance(x,y):return sum(a!=b for a,b in zip(x,y))//2
def main():
    assert len(home)==len(exalt)==len(long)==len(solar)==12
    assert sum(c!='-' for c in exalt)==7
    trials=[];rec=[];joint=[]
    for n,code in zip((7,6),observations()):
        assert code.count('1')==n
        P=patterns(n)
        assert all(m[-1].count('1')==n for m in P)
        for v in P:trials.append([n,code,*v,distance(v[-1],code)])
        conditions=list(dict.fromkeys(z[0] for z in P))
        for basis in conditions+['union']:
            valid=[z for z in P if (z[0]==basis or (basis=='union' and z[0]!='swapped'))]
            images={v[-1] for v in valid}
            scores=[distance(v[-1],code) for v in valid]
            best=min(scores)
            count=Counter();multiplicity=Counter(v[-1] for v in valid)
            for ix in combinations(range(12),n):
                random=''.join(str(int(j in ix)) for j in range(12))
                count[min(distance(q,random) for q in images)]+=1
            assert count[0]==len(images)
            rec.append([n,basis,len(valid),len(images),sum(count.values()),multiplicity[code],best,sum(v for k,v in count.items() if k<=best),max(multiplicity.values())])
            print(rec[-1])
            if n==7 and basis=='houses':
                for v,s in zip(valid,scores):
                    if s>best:continue
                    tag,off,d,z,m=v
                    c=observations()[1]
                    families=orient('a-'*6,off-1,d)
                    halves=orient(solar,off-1,d)
                    joint.append([off,d,SIGNS[off-1],z,m,s,mask(families),distance(mask(families),c),mask(halves),distance(mask(halves),c)])
    table('sky','marked observed model offset direction code pattern moves',trials)
    table('models','marked model cases distinct total exact moves at_least_as_close max_tied',rec)
    table('fit','offset direction first selected mask moves male swap_male solar swap_solar',joint)
    print('fit',len(joint),joint[:3])
if __name__=='__main__':main()
