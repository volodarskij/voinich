from source import *
T=B/'glyph'
K=load(T/'key.tsv')
R=[]
for i in [1,2]:
    d={x['card']:x for x in load(T/f'r{i}.tsv')}
    assert len(d)==len(K)==41
    C=Counter()
    for a in K:
        r=d[a['card']]
        if a['locus'].startswith('exam'):print(i,a['card'],a['locus'],a['g'],r['choice'],r['confidence'])
        else:C[a['g'],r['choice']]+=1
    print(i,C,'accuracy',sum(v for (p,q),v in C.items() if p==q),sum(C.values()))
    R.append(d)
print('differences',[(a['card'],a['locus'],a['g']) for a in K if len(set(d[a['card']]['choice'] for d in R))==2])
