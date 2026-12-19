"""Diagnostic audit of false rejection under genuine random substitutions."""
from test_variant import *
def tryone(x):
    c,seed=x
    masked=hide(base,c,seed)
    t=permute((masked,'hidden',c,'q+end',seed+17734,'sim'+c,999))
    t['seed']=seed
    return t
base=[r for r in tokens() if r.end and r.c not in ['m','g','delete']]
if __name__=='__main__':
    with ProcessPoolExecutor(4) as executor:
        res=list(executor.map(tryone,[(c,s) for c in 'rlyn' for s in range(510,710)]))
    write(HERE/'calibration.tsv',res)
    for c in 'rlyn':
        p=np.array([r['p'] for r in res if r['ref']==c])
        print(c,len(p),np.mean(p),sum(p<.05),sum(p*16<.05),p[:5])
