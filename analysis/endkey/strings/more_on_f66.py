"""Require T on f66r. Separate strong transcribed spaces from comma delimiters."""
from transfer import *
from itertools import combinations
# ZL comma after qotey, qoty, oteey. Four other forms use only unambiguous stops.
BASE=['oteedy','qotedy','oteody','otey']
EXTRA=['qotey','qoty','oteey']
ADD=BASE+EXTRA+['qoteeod']
def extensions(db,choices,rev=False):
    absent=Counter();report=[];rpts=[];arlist=[];masks=defaultdict(set)
    wants=defaultdict(set)
    # Anchor qotedy, always present among the four clear-boundary T forms.
    for m,i,v in choices:
        q,o,k,e,b,d,y,x=v
        wants[q+o].add(e+d+y)
    by=defaultdict(list)
    for w in sorted(db):
        for i in range(1,len(w)-1):
            h=w[:i]
            if h not in wants:continue
            for j in range(i+1,len(w)):
                if w[j:] in wants[h]:by[h,w[j:]].append(w[i:j])
    def plain(s):return s[::-1] if rev else s
    def add_ar(m,i,q,o,k,e,b,d,y,x):
        # A nonempty common a+r, evaluated even when t and k are allowed to merge.
        after_qok=after(q+o+k)
        ar=[s for s in after_qok if len(s)>=2 and q+o+k+b+d+s in db]
        with_ok=[s for s in ar if o+k+s in db]
        arlist.append([m,i,len(ar),len(with_ok),','.join(plain(s) for s in with_ok[:5])])
        return with_ok
    after=lefts(db)
    for m,i,v in choices:
        q,o,k,e,b,d,y,x=v
        assert e+d+y
        sets=[0]*10
        with_ok=add_ar(m,i,*v) if m in ('rev','X','e','y') else None
        if m in ('rev','X','e','y'):masks[m]
        for t in by[q+o,e+d+y]:
            tests=(o+t+b+d+y,q+o+t+e+d+y,o+t+e+x+d+y,o+t+e+y,q+o+t+e+y,q+o+t+y,o+t+b+y,q+o+t+b+o+d)
            assert tests[1] in db
            if m in ('rev','X','e','y'):
                mask=sum(1<<j for j,s in enumerate(tests) if s in db)
                if t!=k:masks[m].add(mask)
                if m=='rev' or (m=='X' and mask&15==15):
                    rpts.append([m,i,plain(t),int(t==k),*[plain(w) if w in db else '-'+plain(w) for w in tests]])
            diff=int(t!=k)
            sets[0]+=1;sets[1]+=diff
            if not (tests[0] in db and tests[2] in db and tests[3] in db):continue
            sets[2]+=1;sets[3]+=diff
            if tests[7] in db:
                sets[4]+=1;sets[5]+=diff
            if not all(s in db for s in tests[4:7]):continue
            sets[6]+=1;sets[7]+=diff
            if tests[7] in db:
                sets[8]+=1;sets[9]+=diff
        report.append([m,i,*sets])
    return report,rpts,masks,arlist
def main():
    c=banks()
    keys=defaultdict(list)
    for m,v in getkeys():keys[m].append(v)
    allrows=[];details=[];minimal=[];ar=[]
    for rev in (True,False):
        db=set(x[::-1] for x in c) if rev else set(c)
        choices=[(m,i,v) for m,maps in keys.items() if (m=='rev')==rev for i,v in enumerate(maps)]
        rows,rpts,masks,arlist=extensions(db,choices,rev)
        details.extend(rpts);ar.extend(arlist)
        for m,ms in masks.items():
            first=[]
            for n in range(4):
                first=[comb for comb in combinations((0,2,3),n) if not any(all(mask>>j&1 for j in comb) for mask in ms)]
                if first:break
            print('distinct t, qotedy plus minimum extra clear forms',m,first)
            for u in first:minimal.append([m,','.join([ADD[1]]+[ADD[j] for j in u])])
        for m in sorted(set(r[0] for r in rows)):
            part=[r[2:] for r in rows if r[0]==m]
            sums=[sum(col) for col in zip(*part)]
            rem=[sum(bool(z) for z in col) for col in zip(*part)]
            print(m,'values',len(part),'T extensions',sums,'keys',rem)
            allrows.extend([[m,name,len(part),*vals] for name,vals in [('T_extensions',sums),('keys',rem)]])
    write('f66_more.tsv','mode count n base_T base_diff four four_diff four_plus_eod four_plus_eod_diff seven seven_diff eight eight_diff',allrows)
    write('f66_cases.tsv','mode id t_value equals_k '+' '.join(ADD),details)
    write('f66_minimum.tsv','mode forms',minimal)
    write('f66_ar.tsv','mode id qokar_qokeedar also_okar ar_examples',ar)
    assert len(details)
if __name__=='__main__':main()
