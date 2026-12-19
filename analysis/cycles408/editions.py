"""Historical LSI readings aligned conservatively, with origin kept explicit."""
from core import *
from manuscript import clean,TRANS
def sources():
    q=read(TRANS)
    raw={}
    for key,name in [('LSI','LSI_ivtff_0d'),('GC','GC2a-n'),('CD','CD2a-n'),('RF','RF1b-er')]:
        dd=defaultdict(dict)
        for s in (B/'inputs'/(name+'.txt')).read_text(encoding="latin1").splitlines():
            m=re.match('^<(f[^,>]+),([^;>]+)(;[A-Z])?>(.*)$',s)
            if not m:continue
            a,t,code,v=m.groups()
            x=code[1] if code else key
            assert x not in dd[a]
            dd[a][x]=v.strip()
        raw[key]=dd
    return q,raw
def compact(v,lsi=False):
    v=clean(v)
    if lsi:v=v.replace('!','')
    return re.sub('[^a-z?]','',v)
def assess():
    q,raw=sources()
    H={a:compact(x['H'],True) for a,x in raw['LSI'].items() if 'H' in x}
    known={r['locus']:compact(r['IT']) for r in q if r['IT']}
    counts=Counter();filled=0;bad=[]
    from difflib import SequenceMatcher
    for a,h in H.items():
        comp=known.get(a,'')
        if h==comp:filled+=1;continue
        counts[a.split('.')[0]]+=1
        matches=[b for b,v in known.items() if b.split('.')[0]==a.split('.')[0] and v==h]
        like=SequenceMatcher(None,h,comp,autojunk=False).ratio()
        bad.append((a,h,comp,like,' '.join(matches)))
    write('lsi_compare.tsv','old H IT similarity exact_alternatives',bad)
    print('H',len(H),'identical',filled,'mismatch',len(bad),'less .8',sum(r[3]<.8 for r in bad), 'alts',sum(bool(r[4]) for r in bad))
    print(counts.most_common(9))
if __name__=='__main__':assess()
RENUMBER={'f102r2.1':'f102r2.13','f102r2.7':'f102r2.14','f102r2.13':'f102r2.15',
          'f112r.46':'f112r.45','f112v.44a':'f112v.45','f112v.45':'f112v.46'}
def align():
    q,d=sources()
    chart={r['locus']:r for r in q}
    byloc=defaultdict(list)
    audit=[];extra=[];labels={};flag={}
    for old,v in d['LSI'].items():
        a=RENUMBER.get(old,old)
        if a not in chart:
            for k,t in v.items():extra.append((old,k,t))
            continue
        assert a not in labels
        h=compact(v.get('H',''),True)
        y=compact(chart[a]['IT'])
        shift=0
        if not h:status='address'
        elif h==y:status='renumbered' if old!=a else 'same'
        elif len(y)==len(h) and y in h+h:status='rotation';shift=(h+h).find(y)
        else:status='modified'
        audit.append((old,a,status,shift,len(h),len(y)))
        labels[a]=old
        flag[a]=status
        for code,t in v.items():
            value=clean(t).replace('!','')
            if not compact(t,True):continue
            byloc[a].append((code,value))
    assert len({r[1] for r in audit})==len(audit)
    for code in ('GC','CD','RF'):
        for loc,vals in d[code].items():
            assert loc in chart or code=='GC'
            if loc in chart:byloc[loc].append((code,clean(vals[code])))
    write('lsi_addresses.tsv','LSI new reason rotation H_length IT_length',audit)
    write('lsi_margins.tsv','old code original',extra)
    write('historical.tsv','locus source_address source text',((a,labels.get(a,a) if len(k)==1 else a,k,t) for a,items in byloc.items() for k,t in items))
    print('LSI',Counter(r[2] for r in audit),'sources',Counter(k for vs in byloc.values() for k,t in vs))
    return q,byloc,labels,flag
if __name__=='__main__':align()
