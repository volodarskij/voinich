"""Can we locate an unprinted editorial division? See BREAKS.md."""
import re
from collections import Counter
from dataclasses import dataclass
from itertools import accumulate
from math import log2
from common import np, group, read, write, sheet
from order import win, suitable

@dataclass(frozen=True)
class Case:
    kind:str
    q:str
    page:str
    name:str
    ix:int
    word:str
    splits:tuple

    def divided(self,cuts):
        return ''.join((' ' if n in cuts else '')+a for n,a in enumerate(self.word))

def used(r):
    return r.kind=='P0' and r.lang in ('A','B')

def clean(r):
    return all(r.words) and all(t=='.' for t in r.cuts) and ',' not in r.raw

def known(r,i):
    return bool(r.words[i]) and (i==0 or r.cuts[i-1]=='.') and (i==len(r.words)-1 or r.cuts[i]=='.')

def estimate(zl):
    qct={}
    for q in sorted(set(r.q for r in zl)):
        dots,inside,words=Counter(),Counter(),Counter()
        for row in zl:
            if row.q==q or not used(row):continue
            w=row.words
            for i,s in enumerate(w):
                if not known(row,i):continue
                words[s]+=1
                inside.update(a+b for a,b in zip(s,s[1:]))
                if i and known(row,i-1):
                    dots[w[i-1][-1]+s[0]]+=1
        qct[q]=dots,inside,words
    return qct

def strict_rows(zl,it):
    for row in zl:
        if not used(row) or not clean(row):continue
        other=it.get(row.name)
        if not other or other.kind!=row.kind or not clean(other):continue
        if ''.join(row.words)!=''.join(other.words):continue
        bound=set(accumulate(map(len,other.words)))|{0}
        pos=0
        for i,s in enumerate(row.words):
            end=pos+len(s)
            if pos in bound and end in bound and len(s)>1:
                split=tuple(k-pos for k in sorted(bound) if pos<k<end)
                yield Case('P0_exact',row.q,row.p,row.name,i+1,s,split)
            pos=end

def local_rows(zl,it):
    # Compare one ZL word with one/two IT words. The adjacent complete
    # groups must both be unchanged, and the window must be unique.
    for row in zl:
        if not used(row):continue
        other=it.get(row.name)
        if not other or other.kind!=row.kind:continue
        def ok(r,a,b):
            return all(known(r,k) for k in range(a,b))
        for i in range(1,len(row.words)-1):
            if not ok(row,i-1,i+2):continue
            left,s,right=row.words[i-1:i+2]
            if len(s)<2 or ''.join(row.words).count(left+s+right)!=1:continue
            if ''.join(other.words).count(left+s+right)!=1:continue
            hits=[]
            for j in range(1,len(other.words)-1):
                if other.words[j-1]!=left:continue
                for m in (1,2):
                    if j+m>=len(other.words) or other.words[j+m]!=right:continue
                    if ''.join(other.words[j:j+m])!=s or not ok(other,j-1,j+m+1):continue
                    hits.append(() if m==1 else (len(other.words[j]),))
            if len(hits)==1:
                yield Case('P0_local',row.q,row.p,row.name,i+1,s,hits[0])

def labels(zl,it):
    strict=suitable(zl)
    book={r.name:r for r in zl}
    mult=suitable(it.values())
    for name,row in mult.items():
        a=book.get(name)
        if not a or a.kind!=row.kind or not clean(a) or ''.join(a.words)!=''.join(row.words):continue
        if len(a.words)==1:
            yield Case('L_joined',a.q,a.p,name,1,a.words[0],tuple(accumulate(map(len,row.words[:-1]))))
        if name in strict and len(a.words)==2 and a.words==row.words:
            yield Case('L_shared',a.q,a.p,name,1,''.join(a.words),(len(row.words[0]),))

def tests(zl,it):
    return [*labels(zl,it),*strict_rows(zl,it),*local_rows(zl,it)]

def candidates(s,freq):
    dots,intra,words=freq
    blocked=set()
    for pat in re.finditer(r'c[ktfp]h|[cs]h',s):blocked.update(range(pat.start()+1,pat.end()))
    b={}
    for j in range(1,len(s)):
        k=s[j-1:j+1]
        v=log2((dots[k]+.5)/(intra[k]+.5))
        b[j]=(v,-abs(2*j-len(s)),(words[s[:j]]+.5)*(words[s[j:]]+.5),v if j not in blocked else -1e10)
    return b

def top(m,method=0):
    hi=max(v[method] for v in m.values())
    return [k for k in m if m[k][method]>=hi-1e-10]

def stat(case,freq):
    m=candidates(case.word,freq)
    choice=top(m)
    it=case.splits[0] if len(case.splits)==1 else None
    if it:
        vals=[int(it in x)/len(x) for x in [choice,top(m,1),[top(m,2)[0]],top(m,3)]]
        vals.append(1/len(m))
    else: vals=[None]*5
    return [case.kind,case.name,case.ix,case.q,sheet(case.name),case.word,len(case.word),len(case.splits),
            case.divided(case.splits),' / '.join(case.divided([j]) for j in choice),len(choice),*vals,
            m[choice[0]][0],m[choice[0]][2] if it else '',max(v[2] for v in m.values())]

def presence(data,minlen,tag,how):
    groups=group([r for r in data if r[6]>=minlen and r[7]<2],lambda r:(r[1].split('.')[0],r[6]))
    cases=[];pooled=[]
    for (_,size),examples in groups.items():
        neg=[x for x in examples if not x[7]]
        if not neg:continue
        for pos in examples:
            if not pos[7]:continue
            values=[win(pos[how]-a[how]) for a in neg]
            pooled+=values
            cases.append((pos[1],pos[3],pos[5],np.mean(values)))
    if not cases:return []
    q={q:np.mean([r[-1] for r in g]) for q,g in group(cases,lambda r:r[1]).items()}
    return [tag,minlen,'odds' if how==16 else 'dictionary',len(cases),len(pooled),len(q),sum(v>.5 for v in q.values()),
            np.mean(pooled),np.mean([r[-1] for r in cases]),np.mean(list(q.values()))]

def main():
    z=read('ZL')
    it={r.name:r for r in read('IT')}
    cnt=estimate(z)
    cases=tests(z,it)
    scores=[stat(c,cnt[c.q]) for c in cases]
    write('breaks.tsv','set id zl_position quire sheet joined length n_dots reading_IT predicted n_top credit center halves restricted chance odds product_at_top halves_best',scores)
    summary=[];byq=[];possible=[];spots=[]
    for kind,subset in group(scores,lambda r:r[0]).items():
        for minimum in (2,5):
            pos=[r for r in subset if r[6]>=minimum and r[7]==1]
            if not pos:continue
            def values(rs):
                return [len(rs),len(set(r[3] for r in rs)),sum(r[11]==1 for r in rs),sum(0<r[11]<1 for r in rs),
                        *(np.mean([r[i] for r in rs]) for i in range(11,16))]
            summary.append([kind,minimum,len(subset),*values(pos)])
            for q,v in sorted(group(pos,lambda r:r[3]).items()):
                byq.append([kind,minimum,q,*values(v)])
            for metric in [16,18]:
                res=presence(subset,minimum,kind,metric)
                if res:possible.append(res)
    for c in cases:
        if not c.kind.startswith('L'):continue
        dots,inside,words=cnt[c.q]
        for j,v in candidates(c.word,cnt[c.q]).items():
            k=c.word[j-1:j+1]
            spots.append([c.name,c.kind,c.q,j,c.divided([j]),k,dots[k],inside[k],v[0],int(j in c.splits)])
    fields='n quires unique_correct tied_correct credit center halves restricted chance'
    write('positions.tsv','set min_len available '+fields,summary)
    write('positions_quire.tsv','set min_len quire '+fields,byq)
    write('presence.tsv','set min_len method n_pos pairs quires quire_wins pair_auc case_auc quire_auc',possible)
    write('candidates.tsv','id set quire index guess edge dots inside score in_IT',spots)

if __name__=='__main__':main()
