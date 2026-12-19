"""Letter -> nonempty strings of arbitrary length. Non-injective maps allowed."""
from names import *
import sys
def possible(w,v):
    # Candidate images of each letter in word w, over local sequences v.
    # For repeated letters, chunks must not overlap, in the right order.
    # A global singleton could instead be consumed as a wildcard.
    out={}
    for c,num in Counter(w).items():
        places=[j for j,b in enumerate(w) if b==c]
        images=set()
        for a,b,s in v:
            if len(s)<len(w):continue
            for i in range(places[0],len(s)-len(w)+places[0]+1):
                mx=(len(s)-i-len(w)+places[0])//num+1
                for n in range(1,mx+1):
                    sub=s[i:i+n];prev=i
                    for lo,hi in zip(places,places[1:]):
                        prev=s.find(sub,prev+n+hi-lo-1)
                        if prev<0:break
                    if prev<0 or prev+n+len(w)-places[-1]-1>len(s):break
                    images.add(sub)
        out[c]=images
    return out
def domains(seqs,tar):
    local=[possible(t,s) for s,t in zip(seqs,tar)]
    occ=Counter(''.join(tar))
    return {c:set.intersection(*(d[c] for d in local if c in d)) for c in occ if occ[c]>1}
def candidates_enc(src,t,dom,restrict=()):
    # Only enumerate images needed for current word. Unique letters date
    # from a single occurrence, so need no shared variable.
    local={}
    out={}
    windows=[None]*len(t)
    caps={c:max(map(len,vals),default=0) for c,vals in dom.items()}
    def gen(i,j):
        if j==len(t):
            out.setdefault(tuple(sorted(local.items())),(a,base+start,s[start:i],t,tuple(windows)))
            return
        c=t[j]
        avail=len(s)-i-len(t)+j+1
        if avail<=0:return
        if c in local:
            if s.startswith(local[c],i):
                windows[j]=local[c]
                gen(i+len(local[c]),j+1)
            return
        if c not in dom:
            # First and last plaintext symbols with a single occurrence
            # may be shortened by moving the freely chosen endpoint.
            for ln in range(1,(1 if j in (0,len(t)-1) else avail)+1):
                windows[j]=s[i:i+ln]
                gen(i+ln,j+1)
            return
        for ln in range(1,min(caps[c],avail)+1):
            piece=s[i:i+ln]
            if piece not in dom[c]:continue
            local[c]=piece
            windows[j]=piece
            gen(i+ln,j+1)
            del local[c]
    for a,base,s in src:
        for start in range(len(s)-len(t)+1):
            gen(start,0)
    return out
def calculate(seqs,tar,debug=False):
    dom=domains(seqs,tar)
    sizes={};D={};allk={};cert={}
    # Prioritise words with repeated letters and fully constrained domains.
    order=sorted(range(len(tar)),key=lambda i:(any(c not in dom for c in tar[i]),len(set(tar[i]))-len(tar[i]),-len(tar[i])))
    if debug:print('domain', {k:len(v) for k,v in dom.items()},flush=True)
    for i in order:
        w=tar[i]
        col=candidates_enc(seqs[i],w,dom)
        D[i]=col
        sizes[i]=len(col)
        if debug:print(' ',w,len(col),flush=True)
        if not col:return None,sizes,cert
        # Lossless pruning. A longer name already enumerated eliminates
        # impossible spellings of its individual letters in the others.
        for c in set(w)&dom.keys():dom[c]&={dict(k)[c] for k in col}
        if len(D)>1:
            solver=Solver(list(D.values()))
            sol=solver.solution(range(len(D)))
            if sol is None:return None,sizes,cert
    for j,i in enumerate(D):
        a,b,raw,t,pieces=D[i][sol[j]]
        assert ''.join(pieces)==raw
        for c,x in zip(t,pieces):
            assert allk.setdefault(c,x)==x and x
        cert[i]=(a,b,raw,t,' '.join(pieces))
    return allk,sizes,cert
def run():
    rows=[];examples=[];ctrs=[]
    for ed,g,b,kind in product(FILES,[False,True],[False,True],LISTS):
        ctx=(ed,'joined' if g else 'simple','back' if b else 'forward',kind)
        sets=sequences(data(ed),g,b);tar=targets(kind)
        print(ctx,flush=True)
        ans,sizes,cert=calculate(sets,tar,True)
        rows.append((*ctx,int(ans is not None),' '.join(tar[i]+'='+str(n) for i,n in sizes.items()),keystr(ans or {})))
        for i,item in sorted(cert.items()):examples.append((*ctx,SIGNS[i],*item))
        rng=random.Random(51389+len(rows))
        alphabet=sorted(set(''.join(tar)))
        # Give each letter its own initial symbol and 0 to 3 extra signs.
        abc='aodelyiskrtnchpgqmf'
        letters=rng.sample(abc,len(alphabet))
        enc={c:letters[j]+''.join(rng.choices(abc,k=j%4)) for j,c in enumerate(alphabet)}
        sample=[[('test',1,'q'+''.join(map(enc.get,t))+'xy')] for t in tar]
        ck,_,_=calculate(sample,tar)
        assert ck is not None
        ctrs.append((*ctx,keystr(enc),keystr(ck)))
    pre='ed units direction list '
    write('encode.tsv',pre+'solution considered key',rows)
    write('encode_examples.tsv',pre+'sign locus start cipher reading sections',examples)
    write('encode_control.tsv',pre+'planted found',ctrs)
if __name__=='__main__':run()
