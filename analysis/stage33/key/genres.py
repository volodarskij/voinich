#!/usr/bin/env python3
"""Дополнительные сравнения, включая жанровые. Данные сохраняются в виде частот."""
from check import *
import html,json,subprocess
SOURCES={
'pliny':('https://penelope.uchicago.edu/Thayer/L/Roman/Texts/Pliny_the_Elder/25*.html','Ipsa quae','<TABLE CLASS="footer"'),
'celsus':('https://penelope.uchicago.edu/Thayer/L/Roman/Texts/Celsus/5*.html','Dixi de','<HR CLASS="endnotes"'),
'apicius':('https://www.thelatinlibrary.com/apicius/apicius1.shtml','Mellis p.','<table border=0')}
def online():
    out={}
    for lab,(url,start,end) in SOURCES.items():
        raw=subprocess.check_output(['curl','--fail','--silent','--show-error','--location','--retry','2',url])
        s=raw.decode('utf-8','replace')
        ss=s[s.index(start):s.index(end,s.index(start))]
        ss=re.sub(r'<!--.*?-->','',ss,flags=re.S)
        ss=re.sub(r'<[^>]*>',' ',ss)
        ss=html.unescape(ss)
        if lab=='pliny':
            ss=re.sub(r'^\s*[ivxlcdm]+\s*$',' ',ss,flags=re.M)
        words=norm(ss)
        assert len(words)>1000
        out[lab]={'url':url,'sha256':hashlib.sha256(raw).hexdigest(),
                  'counts':summarize(words)}
    (HERE/'genre_counts.json').write_text(json.dumps(out,sort_keys=True,indent=1)+'\n')
SET=('bc','bd','cc','cd')
def grouped(seq,n):
    return [Counter(seq[i:i+n]) for i in range(0,len(seq)-n+1,n)]
def frac(x,s):
    return sum(x[k] for k in s)/x.total()
def summarize(words):
    result={}
    for j in (0,1):
        ww=[''.join(words)] if j else words
        pairs=[w[i:i+2] for w in ww for i in range(len(w)-1)]
        result[str(j)]={'all':Counter(pairs),'parts1000':grouped(pairs,1000),'parts540':grouped(pairs,540)}
    return result
def q(x,p):
    return sorted(x)[max(0,math.ceil(p*len(x))-1)]
def main():
    if '--fetch' in sys.argv: online()
    other=json.loads((HERE/'genre_counts.json').read_text())
    corp={k:v['counts'] for k,v in other.items()}
    ref,held=refs('latin')
    corp['caesar']=summarize(ref)
    corp['cic_sen']=summarize(held)
    text={(book,gr,join):list(units(rr,'an',join))
        for book in ('ZL','IT') for gr,rr in raw_rows(book).items() for join in (0,1)}
    rows=[]; witness=[]; blocks=[]
    for name,src in corp.items():
        for j,s in src.items():
            jj=int(j); b=Counter(s['all']); c=Counter(corp['caesar'][j]['all'])
            b1000=[Counter(x) for x in s['parts1000']]
            b540=[Counter(x) for x in s['parts540']]
            absolute=[tv(x,c) for x in b1000]
            witness.append(dict(book=name,part='plain',join=jj,pairs=b.total(),count=sum(b[k] for k in SET),
                                rate=frac(b,SET),max1000=max(frac(x,SET) for x in b1000),
                                max540=max(frac(x,SET) for x in b540)))
            blocks.append(dict(book=name,part='plain',join=jj,n1000=len(absolute),low=min(absolute),
                           median=q(absolute,.5),p95=q(absolute,.95),high=max(absolute),
                           max540=max(tv(x,c) for x in b540)))
            for (book,gr,join),units1 in text.items():
                if join!=jj: continue
                a=hist(units1)[1]
                rows.append(dict(book=book,part=gr,join=jj,source=name,n_pairs=b.total(),
                            plain_tv_caesar=tv(b,c),lower=flow(a,b,'LR'),free10=flow(a,b,'free10')))
    for (book,gr,join),ww in text.items():
        pairs=[w[i:i+2] for w in ww for i in range(len(w)-1)]
        a=Counter(pairs)
        witness.append(dict(book=book,part=gr,join=join,pairs=a.total(),count=a['bc'],rate=frac(a,['bc']),
                            max1000='',max540=''))
        if gr=='f1r': continue
        c=Counter(corp['caesar'][str(join)]['all'])
        scores=[flow(x,c,'LR') for x in grouped(pairs,1000)]
        blocks.append(dict(book=book,part=gr,join=join,n1000=len(scores),low=min(scores),median=q(scores,.5),
                           p95=q(scores,.95),high=max(scores),max540=''))
    write('genre.tsv',rows);write('ar.tsv',witness);write('blocks.tsv',blocks)
if __name__=='__main__': main()
