"""Trace and test the selected ten-item lookup. Output is conditional on the IVTFF."""
from nulls import *
from variants import variants
def fitted():
    r,=[r for r in read('double.tsv') if r['solution']=='1']
    assert [r[k] for k in ('ed','units','direction','list')]==['IT','joined','forward','notes']
    return dict(v.split('=') for v in r['key'].split())
def ungroup(s):
    rev={v:k for k,v in DIGRAPHS.items()}
    return ''.join(rev.get(c,c) for c in s)
def allhits(key,dd,ts):
    # Both boundaries must be unit boundaries. No matching of half a digram.
    for a,u in dd.items():
        s=units(u,True)
        ix=[j for j,c in enumerate(s) if c not in '.,']
        val=flat(s)
        for i in range(len(val)):
            w=''
            for j in range(i,min(i+max(map(len,ts)),len(val))):
                w+=key.get(val[j],'?')
                if '?' in w or len(w)>max(map(len,ts)):break
                if w in ts:
                    lo,hi=ix[i],ix[j]+1
                    kind=('full' if lo==0 and hi==len(s) else 'whole' if (lo==0 or s[lo-1]=='.') and (hi==len(s) or s[hi]=='.') else 'part')
                    context=ungroup(s[max(0,lo-9):lo])+'['+ungroup(s[lo:hi])+']'+ungroup(s[hi:hi+9])
                    yield a,i+1,val[i:j+1],w,kind,context,' '.join(key[c] for c in val[i:j+1])
def trace():
    key=fitted()
    fit=[];counts=[];extra=[];contexts=[]
    for ed in ['IT','ZL']:
        d=data(ed);z=zodiac(d)
        for i,dd in enumerate(z):
            for p in PAGES[i].split():
                block={a:s for a,s in dd.items() if a.split('.')[0]==p}
                for name in ['notes','months','names','sky']:
                    ts=sorted(set(sum(variants('both'),[]))) if name=='names' else ['sol','luna'] if name=='sky' else targets(name)
                    hits=list(allhits(key,block,ts))
                    for r in hits:
                        right=r[3] in (variants('both')[i] if name=='names' else [] if name=='sky' else [ts[i]])
                        fit.append((ed,SIGNS[i],p,name,int(right),*r))
                    if name=='notes':
                        counts.append((ed,SIGNS[i],p,ts[i],*(sum(r[3]==t for r in hits) for t in ts)))
        for a in ['f1r.1','f68r1.37','f68r2.6','f68r2.31','f68r3.22','f69v.14','f70v2.21','f71v.13','f72v3.23','f73r.22','f73v.22']:
            s=d[a][2];u=units(s,True)
            w=''.join(c if c in '.,' else key.get(c,'?') for c in u)
            contexts.append((ed,a,s,u,w))
        for typ,records in [('zodiac',[a for dd in z for a in dd]),('other',[a for a in d if a.split('.')[0] not in SIG]),('body',[a for a in d if d[a][0].startswith('P') and a.split('.')[0] not in SIG])]:
            seq=''.join(flat(units(d[a][2],True)) for a in records)
            known=sum(c in key for c in seq)
            extra.append((ed,typ,len(records),len(seq),known,seq.count('?'),known/len(seq),' '.join(c+'='+str(n) for c,n in Counter(seq).most_common() if c not in key)))
    write('ten_hits.tsv','ed sign page list right locus start cipher target level context mapping',fit)
    write('ten_counts.tsv','ed sign page expected '+' '.join(targets('notes')),counts)
    write('ten_contexts.tsv','ed locus eva units result',contexts)
    write('ten_coverage.tsv','ed set n units known unsure fraction unknown',extra)
def count_all(D,names,restrict=()):
    solver=Solver(D)
    assignments={};freq=Counter()
    def dfs(mask,sol):
        if not mask:
            key=show(sol,D)
            assert all(key.get(c)==t for c,t in restrict)
            assignments.setdefault(tuple(sorted(key.items())),sol.copy())
            freq['tuples']+=1
            return
        i=min(mask,key=lambda j:mask[j].bit_count()/len(names[j])**4)
        rest=mask.copy();v=rest.pop(i)
        while v:
            bit=v&-v;v^=bit;k=bit.bit_length()-1;nxt={}
            for j,m in rest.items():
                a=m&solver.allowed(i,k,j)
                if not a:break
                nxt[j]=a
            else:
                sol[i]=solver.domain[i][k];dfs(nxt,sol);del sol[i]
    dfs({j:solver.full[j] for j in range(len(D))},{})
    return assignments,freq['tuples']
def different():
    tar=targets('notes')
    keys=[];summary=[]
    for ed in ['IT','ZL']:
        d=data(ed);S=sequences(d,True,False)
        for mode in ['ten','twelve','whole','shared']:
            DD=[];t=[]
            for i in range(10):
                for pg in (PAGES[i].split() if mode=='twelve' else [None]):
                    subset=[r for r in S[i] if pg is None or r[0].split('.')[0]==pg]
                    if mode=='whole':
                        subset=[]
                        for a,s in zodiac(d)[i].items():
                            u=units(s,True);k=0
                            parts=u.split('.')
                            for j in range(len(parts)):
                                val=''
                                for part in parts[j:]:
                                    val+=part.replace(',','')
                                    if len(val)>len(tar[i]) or '?' in val:break
                                    if val:subset.append((a,k+1,val))
                                k+=len(parts[j].replace(',',''))
                        col={}
                        for a,q,w in subset:
                            for key,value in variable([(a,q,w)],tar[i],1,2).items():
                                if value[2]==w:col[key]=value
                    else:
                        col=variable(subset,tar[i],1,2)
                        if mode=='shared':
                            peer=sequences(data('IT' if ed=='ZL' else 'ZL'),True,False)
                            other=variable(peer[i],tar[i],1,2)
                            col={k:v for k,v in col.items() if k in other}
                    DD.append(col);t.append(tar[i])
            print(ed,mode,list(map(len,DD)),flush=True)
            solutions,n=count_all(DD,t)
            summary.append((ed,mode,len(DD),n,len(solutions)))
            print('maps',n,len(solutions),flush=True)
            for j,(k,q) in enumerate(solutions.items()):
                keys.append((ed,mode,j,keystr(dict(k)),' '.join(DD[i][q[i]][2] for i in sorted(q))))
    write('ten_totals.tsv','ed condition panels tuples partial_maps',summary)
    write('ten_maps.tsv','ed condition num key witness',keys)
if __name__=='__main__':trace();different()
