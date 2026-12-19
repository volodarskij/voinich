from base import *
rr=[r for r in rows() if r.q!='T']
def tab(E,L):
    tails=defaultdict(Counter)
    info=defaultdict(lambda:defaultdict(Counter))
    for x,y in E:
        for a in L:
            if y.startswith(a):
                end=y[len(a):]
                if not end:break
                tails[end][a]+=1
                info[end][a][x[-1]]+=1
                break
    joint=Counter()
    for k,v in tails.items():
        if len(v)<2:continue
        joint[k]=v.total()-max(v.values())
    print('----',L,len(joint),joint.total())
    for k,n in joint.most_common(10):
        print(f'{k:7}',*(f'{a or "-"}: '+','.join(f'{b}{n}' for b,n in info[k][a].most_common(5)) for a in L))
for scope in ['M','A','other']:
    E=[(x,y) for r,i,x,y in edges(rr,True) if ('M' if r.q=='M' else 'A' if r.lang=='A' else 'other')==scope]
    print(scope)
    for L in [('q',''),('qo','o',''),('d','s',''),('ch','sh'),('qo','ch','sh','o')]:
        tab(E,L)
