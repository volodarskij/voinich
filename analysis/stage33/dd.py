from margins import *
from itertools import combinations
def crops():
    paths=[]
    for a in read():
        for w in a.words:
            if 'dd' in w and a.kind.startswith('P'):
                d=fol(a.p)
                t,=[r for r in d['words'] if r[0].startswith(a.name+'.') and w in r[3]]
                x,y,b,c=t[2]
                paths.append(('rows/pairs/'+t[0],url(a.p,f'{x-65},{y-44},{b-x+130},{c-y+88}')))
    fetch(paths,'rows/drawings.tsv')
def test(ed):
    T=defaultdict(list); Q=defaultdict(list)
    for a in read(ed):
        if a.kind[0]=='P':
            if not T[a.p]: Q[a.q].append(a.p)
            T[a.p].append(Counter(pairs(a)))
    D={p:sum(r,Counter()) for p,r in T.items()}
    freq=Counter(z for d in D.values() for z in d)
    print(ed,'pages',[len(Q[q]) for q in 'GHM'])
    W={p:sum(d.values()) for p,d in D.items()}
    for n in [None,3]:
        S={p:set(sum(r[:n],Counter())) for p,r in T.items()}
        count=defaultdict(lambda:np.zeros(4))
        for g,h,m in product(Q['G'],Q['H'],combinations(Q['M'],2)):
            V=(g,h,*m)
            a,b,c,d=map(S.get,V)
            hits=(a&b&(c|d)) | (c&d&(a|b))
            match=min((freq[z] for z in hits),default=1000)
            DD=('d','d') in hits
            if V==('f49v','f66r','f75v','f76r'):
                print('limit',n,'target',DD,match,'pairs',sorted((freq[z],''.join(z)) for z in hits)[:6])
            score=np.array([1.,DD,match<=freq[('d','d')],match])
            adj=m[0].endswith('v') and m[1]==f'f{int(m[0][1:-1])+1}r'
            for opt,weight in [('equal',1),('size',math.prod(W[p] for p in V)),('size-M',W[g]*W[h] if adj else 0),('size-recto',math.prod(W[p] for p in V) if adj and g.endswith('v') and h.endswith('r') else 0)]:
                count[opt]+=weight*score
        for opt,z in count.items():print(opt,int(z[0]),np.round(z[1:3]/z[0],6))
if __name__=='__main__':
    crops()
    for ed in FILES:test(ed)
