"""Re-run the same choice among segmentations and persistence on alternative starts."""
from anchor import *
def variants():
    with SOURCE.open(encoding='utf-8') as fp:
        raw=[x['ZL'] for x in csv.DictReader(fp,delimiter='\t') if x['locus'] in {f'f84r.{i}' for i in range(22,27)}]
    for bits in product([0,1],repeat=4):
        b=iter((1,*bits))
        lines=[words(re.sub(',',lambda _:'.' if next(b) else '',s)) for s in raw]
        seq,roles,ev=tags(lines)
        assert ev==[(3,22)]
        yield ''.join(map(str,bits)),lines,seq,roles
@lru_cache(None)
def prepare(a,b):
    layout=[]
    for label,lines,seq,roles in variants():
        for carry in [False,True]:
            d=effects(seq,roles,(a,b,carry))
            first={};q=[]
            for j,w in enumerate(seq):
                i=first.setdefault(w,j)
                if i!=j:q.append((i,j,(d[j]-d[i])%N))
            layout.append((label,carry,len(seq),q))
    return layout
def best(s,a,b):
    best_len=-1
    for label,carry,n,q in prepare(a,b):
        span=min(n,len(s))
        verify=0
        for i,j,d in q:
            if j>=span:break
            if shift(s[i],d)!=s[j]:
                span=j;break
            if j>=24:verify+=1
        if span>best_len:
            best_len=span;answer=(best_len,verify,label,int(carry))
    return answer
def main():
    first=[];sequel=[];control=[]
    s=fragment()
    exp=best(s,1,-3)
    assert exp[:2]==(43,2)
    ref='pliny_XVIII'
    text={book:''.join(ws) for book,ws in latin().items()}
    p0=text[ref].index(PHRASE)
    for label,lines,seq,roles in variants():
        if label!='0000':continue
        for model in ['flip','state']:
            for row in align(lines,s,RULES[model]):sequel.append([model,*row])
    write('selected.tsv','model pos address word base delta predict actual status stage',sequel)
    for r in csv.DictReader((ROOT/'starts.tsv').open(),delimiter='\t'):
        book=r['book'];p=int(r['offset0'])
        t=text[book][p:p+59].split('#')[0]
        a,b=int(r['d_left']),int(r['d_right'])
        first.append([book,p,r['phrase'],a,b,len(t),*best(t,a,b)])
    for book,ws in latin().items():
        t=text[book];j=0
        for word in ws:
            if j and t[j-1:j+1]=='sl' and (book,j)!=(ref,p0+23):
                rest=t[j+1:j+36]
                if len(rest)==35 and '#' not in rest:
                    control.append([book,j,*best(s[:24]+rest,1,-3)])
            j+=len(word)
    write('competing.tsv','book offset0 phrase left right available best verified split carry',first)
    write('continuations.tsv','book start_l0 best verified split carry',control)
    for name,records in [('competing',first),('controls',control)]:
        print(name,len(records),Counter(x[-4] for x in records))
        print('>=43',sum(r[-4]>=43 for r in records),'of',len(records))
        print('>=43 and verified >=2',sum(r[-4]>=43 and r[-3]>=2 for r in records))
    print('full context',len([r for r in first if r[5]>=43]))
    for row in first:
        if row[-4]>=43:print(row)
if __name__=='__main__':main()
