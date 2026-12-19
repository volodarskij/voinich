from pathlib import Path
import math,csv
from collections import Counter
B=Path(__file__).resolve().parent
def table(f):
 with (B/f).open() as fp:return list(csv.DictReader(fp,delimiter='\t'))
def H(counter):
 s=sum(counter.values())
 return -sum(c/s*math.log2(c/s) for c in counter.values() if c)
def mi(seq):
 a,b=zip(*seq)
 return H(Counter(a))+H(Counter(b))-H(Counter(seq))
T=table('truth.tsv')
D={a['code']:a['name'] for a in table('lines.tsv')}
for rd in ('reader1','reader2'):
 A=table(rd+'/answers.tsv')
 J={r['id']:r['code'] for r in A}
 assert len(A)==len(J)==len(T)
 print(rd)
 bits=[]; met=[]
 for mode in 'ABCD':
    rows=[r for r in T if r['mode']==mode]
    for err in ([None,0,1] if mode in 'AB' else [None]):
        rr=[r for r in rows if err==None or r['error']==str(err)]
        n=len(rr);m=Counter()
        for r in rr:
            a=J[r['id']]
            assert a=='-' or a in D
            if err==None:bits.append((mode in 'AB',a!='-'))
            m['abstain' if a=='-' else 'correct' if a==r['target'] else 'wrong']+=1
        print(mode,err,n,m,end=' ')
        if err==None:
            met.append(m['correct']>=24 if mode in 'AB' else m['wrong']<=2)
        if mode in 'AB':
            # Empirical information bound for this finite uniform sample only.
            s=Counter(r['name'] for r in rr)
            e=m['abstain']; w=m['wrong']
            ub=H(m)+e/n*math.log2(len(s))+w/n*math.log2(max(1,len(s)-1))
            print('H_test %.3f, I_test finite lower bound %.3f'%(H(s),max(0,H(s)-ub)))
        else:print()
 print('detection empirical MI %.5f'%mi(bits),Counter(bits),'met',met)
 for r in T:
    if r['mode']=='MS':print('MS',r['id'],r['old'],J[r['id']],D.get(J[r['id']]))
