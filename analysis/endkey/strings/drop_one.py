"""One-at-a-time removal checks from two independent enumerations."""
from pair import *
from folio import ORDER,LOCAL
TESTS=[('different7',ORDER[:7],True),('relaxed8',ORDER,False),('relaxed15',[w for w in ORDER+LOCAL if w!='dy'],False)]
def mask_checks(tables):
    out=[]
    for name,lst,different in TESTS:
        req=lst[2:]
        full=flag(req)
        stats=Counter();examples={}
        for m,t in enumerate(tables):
            if different and m:continue
            for b,(n,v) in t.items():
                missing=full&~b
                if missing.bit_count()>1:continue
                stats[missing]+=n
                if missing not in examples or tuple(v)<examples[missing]:examples[missing]=tuple(v)
        assert not stats[0]
        for w in req:
            pos=flag([w])
            out.append([name,w,stats[pos],*examples.get(pos,['-']*7)])
    write('drop_mask.tsv','test omitted keys '+' '.join(SIG),out)
    seg=[]
    for replace_d in [False,True]:
        for replace_y in [False,True]:
            for n in (7,8,15):
                req=ORDER[2:n] if n<15 else (ORDER+LOCAL[:-1])[2:]
                if replace_d:req=[w for w in req if w!='dyky']+['dy','ky']
                if replace_y:req=[w for w in req if w!='ykeeody']+['y','keeody']
                f=flag(set(req))
                counts=[sum(n for b,(n,v) in t.items() if b&f==f) for t in tables]
                seg.append([int(replace_d),int(replace_y),n,*counts,sum(counts)])
    write('breaks.tsv','dy_ky y_keeody size e_diff e_merged total',seg)
def other_checks(tab,c):
    out=[]
    for name,lst,different in TESTS:
        for i in [0,1]:
            others=[row for row in tab if (not different or row[0][3]!=row[0][4]) and all(x in c for j,x in enumerate(row[1][:len(lst)]) if i!=j)]
            out.append([name,lst[i],len(others),*(others[0][0] if others else ['-']*7)])
    write('drop_anchors.tsv','test omitted keys '+' '.join(SIG),out)
def main():
    c=banks()
    rows=[]
    for name,lst,diff in TESTS:
        for f in ['drop_anchors.tsv','drop_mask.tsv']:
            for r in csv.DictReader((B/f).open(),delimiter='\t'):
                if r['test']!=name:continue
                w=r['omitted']
                if int(r['keys']):
                    assert not diff or r['e']!=r['ee']
                    assert [s for s in lst if dec(s,r) not in c]==[w]
                    x=dec(w,r)
                else:x='-'
                rows.append([name,w,int(r['keys']),*[r[t] for t in SIG],x])
        n=[r[2] for r in rows if r[0]==name]
        assert len(n)==len(lst)
        if name!='relaxed15':assert all(n)
        print(name,n)
    write('drop_one.tsv','test omitted keys '+' '.join(SIG)+' omitted_reading',rows)
if __name__=='__main__':main()
