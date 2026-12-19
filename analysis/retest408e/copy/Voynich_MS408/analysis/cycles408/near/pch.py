"""Separate paragraph marking from positions in the transcription.
Count occurrences of pchod even away from the beginnings of radial lines.
"""
from points import *
from core import FILES
from collections import Counter,defaultdict
import re
def metadata(ed):
    pat=r'^<(f(?:\d+[rv]\d?|Ros)\.\d+),(.)(..)>(.*)'
    out={}
    for s in FILES[ed].read_text().splitlines():
        m=re.match(pat,s)
        if not m:continue
        k,sym,kind,raw=m.groups()
        a=re.sub(r'<![^>]*>','',raw).strip()
        out[k]=(kind,sym,int(a.startswith('<%>')),int(a.endswith('<$>')))
    return out
def main():
    hit=[];summary=[];rare=[];agg=[];cases=set()
    for ed in FILES:
        meta=metadata(ed);d=data(ed)
        assert meta.keys()==d.keys()
        cats=defaultdict(list)
        for k,(kind,raw,z) in d.items():
            t=flat(z)
            kind,sym,f,l=meta[k]
            cat='radial' if kind in ('Ri','Ro') else 'text' if kind[0]=='P' else 'other'
            for section in ['all',cat]+(['initial' if f else 'inside'] if cat=='text' else []):
                cats[section].append([k,z,t,f,l,kind])
            for j in range(len(t)):
                if not t.startswith('pchod',j):continue
                a=[i for i,c in enumerate(z) if c not in '.,']
                x=a[j];y=a[j+4]+1
                boundary='line' if j==0 else 'group' if z[x-1]=='.' else 'uncertain' if z[x-1]==',' else 'within'
                hit.append([ed,k,kind,cat,f,l,j+1,boundary,int(y-x!=5),z[max(0,x-6):x]+'['+z[x:y]+']'+z[y:y+9]])
                if j==0:cases.add(k)
            if cat=='radial':
                rare.append([ed,k,kind,t[:5],int(t.startswith('pchod')),int(t.startswith(('p','f'))),int('pchod' in t),z])
        for category,seq in cats.items():
            cs=[x[2] for x in seq]
            for prefix in ['p','f','pc','pch','pcho','pchod','ch','chod']:
                sub=[k for k,z,t,f,l,kind in seq if t.startswith(prefix)]
                summary.append([ed,category,prefix,len(seq),sum(t.startswith('p') for t in cs),len(sub),
                                sum(t.count(prefix) for t in cs),sum(t.count(prefix)>0 for t in cs)])
        # Frequency of an equal five-character beginning conditional on leading p.
        for start in ('p','f','pf'):
            for col in ('text','initial'):
                seq=[q for q in cats[col] if q[2] and q[2][0] in start and '?' not in q[2][:5] and len(q[2])>=5]
                pairs=[(u,v) for i,u in enumerate(seq) for v in seq[i+1:]]
                n=sum(u[2][:5]==v[2][:5] for u,v in pairs)
                g=sum(u[2][:5]==v[2][:5]=='pchod' for u,v in pairs)
                agg.append([ed,start,col,len(seq),len(pairs),n,g,n/max(len(pairs),1)])
    tbl('p_occurrences','edition locus kind class paragraph end offset boundary across context',hit)
    tbl('p_counts','edition class prefix n p starts anywhere lines',summary)
    tbl('p_radial','edition locus kind prefix pchod p_or_f contains text',rare)
    tbl('p_collisions','edition initial class rows pairs prefix5 pchod fraction',agg)
    hist=read('historical.tsv');u=[]
    for r in read('reading.tsv'):
        if r['locus'] not in cases:continue
        k=r['locus']
        u.append([k,*[metadata(ed).get(k,(0,0,''))[2] for ed in FILES],r['ZL'][:15],r['IT'][:15],
                  *[' '.join(q['text'].split()[:2]) for name in ['C','U','V','RF','F'] for q in [next((t for t in hist if t['locus']==k and t['source']==name),{'text':''})]]])
    tbl('p_variants','locus start_zl start_it ZL IT C U V RF F',u)
    for row in summary:
        if row[2]=='pchod':print(*row)
if __name__=='__main__':main()

