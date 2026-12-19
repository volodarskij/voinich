"""Sensitivity checks after the main comparisons, see EXTRA.md."""
from collections import Counter, defaultdict
from statistics import mean
import csv
import re
import repertoire as main


def lcs(a,b):
    # List of matching index pairs. On ties, discard the later group from a first.
    m,n=len(a),len(b)
    g=[[[] for _ in range(n+1)] for _ in range(m+1)]
    for i,x in enumerate(a,1):
        for j,y in enumerate(b,1):
            g[i][j]=(g[i-1][j-1]+[(i-1,j-1)] if x and x==y else
                     max(g[i-1][j],g[i][j-1],key=len))
    return g[m][n]


def strict(row):
    if any(row[t+'_type'][1:2]!='P' for t in ('ZL','IT')):return []
    a,b=[main.decode(row[t],False) for t in ('ZL','IT')]
    sides=re.sub(r'<![^>]*>|<[%$]>|<@H=[^>]+>','',row['ZL'])
    sides=re.sub(r'\[[^\]]+\]','?',sides).replace('{','').replace('}','')
    sep=re.findall(r'<->|<~>|[.,]|\s+',sides.strip('., '))
    assert len(sep)+1==len(a)
    return [a[i] for i,j in lcs(a,b) if 0<i<len(a)-1 and 0<j<len(b)-1 and sep[i-1]==sep[i]=='.']


def compress(w):
    w=w.replace('sh','ch').replace('t','k')
    w=re.sub('(?<!e)ee(?!e)','e',w)
    return re.sub('(?<!i)iin$','in',w)


def get(ed):
    words=defaultdict(list)
    pages=defaultdict(list)
    for row in main.LINES:
        page=row['page']
        m=main.META[page]
        label=m['Q']+m['B']
        if page=='f66r':
            label='f66r'
        elif not ((m.get('I')=='H' and m.get('L')=='B') or
                  (m['Q']=='M' and m.get('H')=='2') or (m['Q']=='T' and label!='T2' and m.get('H')=='3')):
            continue
        if ed=='strict':
            w=strict(row)
        elif row[ed+'_type'][1:2]=='P':
            w=list(filter(None,main.decode(row[ed],False)[1:-1]))
        else:
            continue
        words[label].extend(w)
        pages[label,page].extend(w)
    return words,pages


def check(ed,hands):
    d,pages=get(ed)
    if ed!='strict':
        same=main.blocks(ed)[0]
        assert all(d[k]==v for k,v in same.items())
    test=list(hands)
    donor=set(w for b in d if b[0] in 'MT' for w in d[b])
    target=min(120,min(len(d[b]) for b in test))
    hist={b:Counter(map(len,d[b])) for b in test}
    shared={i:min(h[i] for h in hist.values()) for i in range(1,30)}
    def novel(b):
        return sum(shared[len(w)]/hist[b][len(w)] for w in d[b] if w not in donor)/sum(shared.values())
    for b in test:
        a,t=main.rare(d[b],target)
        ca,ct=main.rare([compress(w) for w in d[b]],target)
        main.record('strict',edition=ed,block=b,hand=hands[b],tokens=len(d[b]),n=target,types=a,tri=t,
                    merged_types=ca,merged_tri=ct,matched_n=sum(shared.values()),absent=novel(b))
    matched=[(b,p) for b,p in pages if b in test]
    npage=min(len(pages[k]) for k in matched)
    assert npage>0
    for b,p in matched:
        raw=pages[b,p]
        main.record('sides',edition=ed,block=b,page=p,hand=hands[b],tokens=len(raw),n=npage,
                    types=main.rare(raw,npage)[0],merged=main.rare([compress(w) for w in raw],npage)[0])
    extra=test+['f66r']+[b for b in d if b[0]=='T']
    n=min([120]+[len(d[b]) for b in extra])
    for b in extra:
        main.record('f66r',edition=ed,block=b,hand=hands.get(b,b),tokens=len(d[b]),n=n,types=main.rare(d[b],n)[0])
    for h in sorted(set(hands.values())):
        labels=[b for b in test if hands[b]==h]
        for k in main.MASKS:
            c=Counter()
            for b in labels:
                for key,val in main.choices(d[b]).items():
                    if key[0]==k:
                        c[key[1],0]+=val[0]
                        c[key[1],1]+=val[1]
            for f,_ in c:
                if _==0:
                    main.record('forms',edition=ed,hand=h,mask=k,frame=f,x=c[f,0],y=c[f,1])
    old=[b for b in test if b in ('F1',) or hands[b]=='2']
    main.record('attrib',edition=ed,n=target,mean_2=mean(main.rare(d[b],target)[0] for b in old if b!='F1'),
                with_F1=mean(main.rare(d[b],target)[0] for b in old),
                rank_F1=1+sum(main.rare(d[b],target)[0]>main.rare(d['F1'],target)[0] for b in old))


def summarize():
    def table(name):
        with (main.BASE/(name+'.tsv')).open() as f:
            return list(csv.DictReader(f,delimiter='\t'))
    for e in main.ED:
        edges=[r for r in table('edges') if r['edition']==e]
        gap=next(float(r['gap']) for r in edges if r['right']=='f115r.13')
        main.record('edge_rank',edition=e,gap=gap,at_least=sum(float(r['gap'])>=gap for r in edges),total=len(edges))
        rows=[r for r in table('transfer') if r['edition']==e]
        def avg(sub,k):
            return mean(float(r[k]) for r in sub if r[k])
        for h in '235MT':
            sub=[r for r in rows if r['hand']==h and (h in 'MT' or r['omit']=='none')]
            main.record('habits',edition=e,hand=h,common=avg(sub,'common'),
                        baseline=mean(float(r['baseline'])/float(r['n_same']) for r in sub),
                        M=avg(sub,'M'),blocks=len(sub))
        for drop in sorted({r['omit'] for r in rows}):
            eff=[avg([r for r in rows if r['hand']==h and r['omit']==drop],'M') for h in '235']
            main.record('donors',edition=e,omit=drop,M2=eff[0],M3=eff[1],M5=eff[2],diff23=eff[0]-eff[1])


if __name__=='__main__':
    for e in ('ZL','IT','strict'):
        check(e,main.blocks('ZL')[1])
    summarize()
    main.write()
