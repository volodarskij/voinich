"""Conservative filters on the number of grids that could admit any assignment."""
from shared import *

def nested(y,labels):
    for s in labels:
        if s==y:continue
        if s.endswith(y):yield s,s[:len(s)-len(y)],0
        if y.endswith(s):yield s,y[:len(y)-len(s)],1

def screen(cols,mask,rev,pairs,labels,nests,drop):
    # At most drop distinct word types can be absent, hence at most drop
    # completely disjoint construction groups can have missing words.
    n,A8,E14=5-drop,8-drop,14-drop
    if mask.bit_count()<36-drop:return -1,None
    stage=0
    if max(map(len,pairs.values()),default=0)<n:return stage,None
    stage=1
    for y in cols:
        N=[]
        for s,x,side in nests[y]:
            if s in cols:continue
            sources=sum(1<<p[side] for p in pairs.get(x,()))
            if sources.bit_count()>=n:stage=max(stage,2)
            if (mask&rev[s]).bit_count()<A8 or (rev[y]&rev[s]).bit_count()<E14:continue
            if (sources&mask&rev[s]).bit_count()>=n:stage=max(stage,3)
            N.append((s,sources))
        for d,d1 in N: # edy
            if d1.bit_count()<n:continue
            for b,d2 in N: # eedy
                if b==d:continue
                both=rev[y]&rev[d]&rev[b]
                common=mask&both
                if both.bit_count()<E14 or common.bit_count()<A8:continue
                if (d1&common).bit_count()<n or (d1&d2&common).bit_count()<2-drop:continue
                stage=max(stage,4)
                for e,d3 in N: # ey
                    if e in (d,b):continue
                    cand=both&rev[e]
                    common=mask&cand
                    if cand.bit_count()<E14 or common.bit_count()<A8:continue
                    if (d1&common).bit_count()<n or (d1&d2&common).bit_count()<2-drop or (d1&d3&common).bit_count()<1-drop:continue
                    stage=max(stage,5)
                    for other,m in labels.items(): # eey is unrestricted
                        if other in cols or other in (d,b,e):continue
                        if (cand&m).bit_count()<E14:continue
                        full=common&m
                        if full.bit_count()<A8:continue
                        if (d1&full).bit_count()<n or (d1&d2&full).bit_count()<2-drop or (d1&d3&full).bit_count()<1-drop:continue
                        return 6,(y,d,b,e,other)
    return stage,None

def test(c,empty,loss=2):
    stems,rev=index(c,empty)
    labels={s:rev[s] for s in sorted(rev) if rev[s].bit_count()>=14-loss}
    nests={}
    for cols,mask in grids(rev,36-loss):
        for y in cols:
            if y not in nests:nests[y]=list(nested(y,labels))
        pairs=edges(stems,mask)
        stages=[]
        for d in range(loss+1):
            stage,witness=screen(cols,mask,rev,pairs,labels,nests,d)
            if stages:assert stage>=stages[-1]
            stages.append(stage)
            if stage<1:continue
            k=max(map(len,pairs.values()))
            x=min(x for x,v in pairs.items() if len(v)==k)
            yield (d,stage,cols,mask.bit_count(),k,x,','.join(stems[i] or '∅' for i,j in pairs[x]),witness)
        yield stages

def matrix(c):
    p=allstarts(c,SUF);z=allstarts(c,ALT)
    assert p=={r['start'] for r in csv.DictReader((A/'sixprobe/five.tsv').open(),delimiter='\t')}
    m1={u+s:(u,s) for u in p for s in SUF}
    m2={u+s:(u,s) for u in z for s in ALT}
    joint={**m1,**m2}
    assert [len(x) for x in (p,z,p&z,m1,m2,m1.keys()&m2.keys(),joint)]==[14,36,8,70,180,16,234]
    print('forms and tokens E,A,both,union',[(len(d),sum(c[w] for w in d)) for d in (m1,m2,m1.keys()&m2.keys(),joint)])
    print('shared stems',sorted(p&z))
    for s in SUF:
        print(s,[u for u in sorted(p) if u+s in m2])
    write('cells.tsv','word E_start E_end A_start A_end tokens',[[w,*m1.get(w,('','')),*m2.get(w,('','')),c[w]] for w in sorted(joint)])

def main():
    out=[];details=[]
    for name,c in bank():
        if name=='open56':matrix(c)
        for rev in [False,True]:
            words=[w[::-1] if rev else w for w in c]
            for empty in [False,True]:
                counts=[[0]*7 for _ in range(3)]
                for rec in test(words,empty):
                    if isinstance(rec,list):
                        for d,stage in enumerate(rec):
                            for j in range(stage+1):counts[d][j]+=1
                    else:
                        d,stage,cols,rows,n,x,ps,key=rec
                        details.append([name,int(rev),int(empty),d,stage,','.join(s or '∅' for s in cols),rows,n,x,ps,','.join((s or '∅') for s in key) if key else ''])
                for d,vals in enumerate(counts):
                    out.append([name,len(c),int(rev),int(empty),d,*vals])
                print(name,len(c),'reverse',int(rev),'empty',int(empty),counts,flush=True)
    write('filters.tsv','dictionary size reverse empty missing A paired nested paired_support two_links three_links E_support',out)
    write('examples.tsv','dictionary reverse empty missing stage A_ends A_starts max_pairs first_max_insertion shorter_starts E_ends_if_survive',details)

if __name__=='__main__':main()
