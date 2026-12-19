from data import *
import numpy as np
import csv
def pval(v):
    a=np.zeros(1)
    for x in v: a=np.hstack((a+x,a-x))
    return (a>=sum(v)-1e-12).mean()
with open(root/'diagnostic.csv','w') as out:
    tab=csv.writer(out)
    tab.writerow('db task n acc_F acc_sym bits_F bits_sym F_minus_B F_minus_sym p_F_minus_sym'.split())
    for db in ('ZL','IT','LAT'):
        data=list(csv.DictReader(open(root/f'{db}.tsv'),delimiter='\t'))
        new=list(csv.DictReader(open(root/f'{db}_sym.tsv'),delimiter='\t'))
        assert len(new)==len(data)
        for r,s in zip(data,new):
            assert all(s[k]==r[k] for k in r if k in s)
            r['sym']=s['sym']
        def evaluate(task,subset):
            q,idx=np.unique([r['q'] for r in subset],return_inverse=True)
            def logits(m):return np.array([float(r[m]) for r in subset])
            def bits(m):return 1-np.logaddexp(0,-logits(m))/np.log(2)
            def acc(m):return .5+.5*np.sign(logits(m)).mean()
            a,b=bits('F'),bits('sym')
            row=[db,task,len(subset),acc('F'),acc('sym'),a.mean(),b.mean(),(a-bits('B')).mean(),(a-b).mean(),pval(np.bincount(idx,weights=a-b))]
            tab.writerow(row)
            print(*[round(x,5) if isinstance(x,float) else x for x in row])
        e=[r for r in data if r['edge']=='1']
        evaluate('edge',e)
        evaluate('equal',[r for r in data if r['equal']=='1'])
        evaluate('adjacent',[r for r in e if int(r['j'])==int(r['i'])+1])
        evaluate('distant',[r for r in e if int(r['j'])>int(r['i'])+2])
        if db!='LAT':
            for lang in ['A','B']:evaluate(lang,[r for r in e if r['L']==lang])
            evaluate('outside_M_T',[r for r in e if r['q'] not in ('M','T')])
