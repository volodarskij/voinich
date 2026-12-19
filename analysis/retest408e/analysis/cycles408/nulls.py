"""Exact searches with nulls or arbitrary two-letter expansions."""
from names import *
import sys
def variable(src,target,minlen,maxlen,limit=40):
    # Search from the first contributing glyph through the last. Local
    # absence of a sign never constrains its mapping on another page.
    n=len(target)
    out={}
    def extend(i,j):
        if j==n:
            out.setdefault(tuple(sorted(key.items())),(address,base+start,s[start:i],target))
            return
        if i==len(s) or (len(s)-i)*maxlen<n-j:return
        c=s[i]
        if c in key:
            t=key[c]
            if target.startswith(t,j):extend(i+1,j+len(t))
        else:
            for ln in range(max(minlen,int(i==start)),min(maxlen,n-j)+1):
                if ln==0 and sum(x=='' for x in key.values())>=limit:continue
                key[c]=target[j:j+ln]
                extend(i+1,j+ln)
                del key[c]
    for address,base,s in src:
        key={}
        for start in range(len(s)):extend(start,0)
    return out
def build(seqs,tar,fam):
    # When result strings have length 0 or 1, an extra null or an extra
    # homophone spends one of the |EVA| - |plaintext| excess letters.
    total=len(set(''.join(s for t in seqs for a,p,s in t)))
    excess=total-len(set(''.join(tar)))
    D=[]
    for src,t in zip(seqs,tar):
        if fam=='silent':
            col=variable(src,t,0,1,excess)
            col={key:v for key,v in col.items() if len(key)-len(set(t))<=excess}
        elif fam=='double':
            col=variable(src,t,1,2)
        elif fam=='both':
            col=variable(src,t,0,2)
        else:raise ValueError(fam)
        D.append(col)
    return D
def run(fam):
    table=[];examples=[];checks=[]
    for ed,g,b,kind in product(FILES,[False,True],[False,True],LISTS):
        ctx=(ed,'joined' if g else 'simple','back' if b else 'forward',kind)
        sets=sequences(data(ed),g,b);tar=targets(kind)
        D=build(sets,tar,fam)
        print(ctx, list(map(len,D)),flush=True)
        solver=Solver(D)
        pick=list(range(10))
        sol=solver.solution(pick,[len(t)**4 for t in tar] if fam=="double" else None)
        key={}
        if sol is None:
            for j in list(pick) if fam=="silent" else []:
                if solver.solution([i for i in pick if i!=j]) is None: pick.remove(j)
        else:
            key=show(sol,D)
            for j in sorted(sol):examples.append((*ctx,SIGNS[j],*D[j][sol[j]]))
        print(' ',pick,keystr(key),flush=True)
        table.append((*ctx,*map(len,D),int(sol is not None),'-' if sol is not None else ' '.join(tar[j] for j in pick),keystr(key)))
        alphabet=sorted(set(''.join(tar)))
        enc=dict(zip(alphabet,list('aodelyiskrtnchpgqmf')))
        injected=[]
        for j,w in enumerate(tar):
            s=''.join(map(enc.get,w))
            if fam=='silent':s='z'.join(s)
            else:s=s[0]+'z'+s[3:]
            injected.append([('control',1,s)])
        # For variable pairs a different symbol is needed for every
        # different digram. Plant the same one where it occurs.
        if fam!='silent':
            pair=tar[-1][1:3]
            for j,w in enumerate(tar):
                s=''.join(enc.get(c,'z') for c in w.replace(pair,'!'))
                injected[j]=[('control',1,s)]
        ctr=build(injected,tar,fam)
        ctrsol=Solver(ctr).solution(range(10))
        assert ctrsol is not None
        ck=show(ctrsol,ctr)
        checks.append((*ctx,keystr(ck)))
    pre='ed units direction list '
    write(fam+'.tsv',pre+' '.join(SIGNS)+' solution incompatible key',table)
    write(fam+'_examples.tsv',pre+'sign locus start cipher reading',examples)
    write(fam+'_control.tsv',pre+'key',checks)
if __name__=='__main__':run(sys.argv[1])
