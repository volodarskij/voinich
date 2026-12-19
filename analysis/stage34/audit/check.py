from pathlib import Path
from collections import defaultdict,Counter
from functools import lru_cache
from fractions import Fraction
import csv
import sys
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from iv import read

def sides(word, corpus):
    if len(word)<=5:return ()
    match={}
    for page,form in corpus[word[-5:]]:
        if form.endswith(word):continue
        n=5
        while n<min(len(form),len(word)) and word[-n-1]==form[-n-1]:
            n+=1
        if n>match.get(page,0):match[page]=n
    return sorted([(n,p) for p,n in match.items()],reverse=True)

def avoid(n,rows):
    # Count assignments of distinct right hand tokens that miss every marked cell.
    # Pool columns that participate in precisely the same remaining rows.
    masks=[0]*n
    for i,columns in enumerate(sorted(rows,key=len)):
        for j in columns:
            masks[j]|=1<<i
    states={tuple(sorted(Counter(masks).items())):1}
    denominator=1
    for i in range(len(rows)):
        denominator*=n-i
        updated=Counter()
        for state,count in states.items():
            merged=Counter()
            for mask,num in state:
                merged[mask>>1]+=num
            for mask,num in state:
                if mask&1:continue
                merged[mask>>1]-=1
                key=tuple(sorted((m,x) for m,x in merged.items() if x))
                updated[key]+=count*num
                merged[mask>>1]+=1
        states=updated
    return Fraction(sum(states.values()),denominator)

def audit(ed,joined):
    corpus=defaultdict(set)
    pairs=[]
    for row in read(ed,joined):
        if row.kind not in ('P0','P1') or row.q!='T':continue
        for word in row.words:
            if len(word)>=5:
                corpus[word[-5:]].add((row.p,word))
        for i,sep in enumerate(row.cuts):
            a,b=row.words[i:i+2]
            if not a or not b or sep not in ('.',','):continue
            role=(('start' if row.start else 'line') if i==0 else 'inner',i+2==len(row.words))
            pairs.append((row.p,role,min(len(b),10),a,b,row.name,i+1))

    # The other token excludes at most one further side after removing the target.
    @lru_cache(None)
    def best(word,page):
        return [(n,p) for n,p in sides(word,corpus) if p!=page][:2]
    def score(page,a,b):
        return max((x+y for x,p in best(a,page) for y,q in best(b,page) if p!=q),default=0)
    observed=Counter(score(p,a,b) for p,_,_,a,b,_,_ in pairs)
    totals={f'n{h}':sum(n for k,n in observed.items() if k>=h) for h in range(14,19)}
    for mode,indices in {'page':(0,),'length':(2,),'both':(1,2),'full':(0,1,2)}.items():
        groups=defaultdict(list)
        for pair in pairs:
            groups[tuple(pair[k] for k in indices)].append(pair)
        miss={17:Fraction(1),18:Fraction(1)}
        for group in groups.values():
            columns=sorted([(len(pair[4]),pair[4],j) for j,pair in enumerate(group)],reverse=True)
            rows={17:[],18:[]}
            for i,(page,role,ln,a,b,name,pos) in enumerate(group):
                if not best(a,page):continue
                matches={17:[],18:[]}
                for length,word,j in columns:
                    if length-1+best(a,page)[0][0]<17:break
                    s=score(page,a,word)
                    for threshold in matches:
                        if s>=threshold:matches[threshold].append(j)
                if mode=='full' and (name,pos)==('f113r.42',1):
                    for _,word,j in columns:
                        examples.append(dict(ed=ed,join=joined,alternative=group[j][5],
                                             first=a,second=word,score=score(page,a,word)))
                for h in matches:
                    if matches[h]:rows[h].append(matches[h])
            for h in rows:
                if rows[h]:miss[h]*=avoid(len(group),rows[h])
        result=dict(ed=ed,join=joined,model=mode,edges=len(pairs),**totals,
                    ge17=float(1-miss[17]),ge18=float(1-miss[18]))
        if mode=='full':
            print(ed,joined,mode,1-miss[17],1-miss[18])
        results.append(result)

def write(name,rows):
    with (here/name).open('w') as fp:
        writer=csv.DictWriter(fp,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def verify_avoid():
    """Compare the grouped counter to exhaustive enumeration on small boards."""
    from itertools import permutations
    from random import Random
    rng = Random(5873)
    for n in range(1, 8):
        for trial in range(100):
            rows = [[j for j in range(n) if rng.randrange(5) < 2] for i in range(n)]
            count = total = 0
            for perm in permutations(range(n)):
                count += all(p not in row for p, row in zip(perm, rows))
                total += 1
            assert avoid(n, rows) == Fraction(count, total)


if __name__=='__main__':
    verify_avoid()
    examples=[]
    results=[]
    for ed in ['ZL','IT']:
        for joined in [0,1]:
            audit(ed,joined)
    write('exact.tsv',results)
    write('swap.tsv',examples)
