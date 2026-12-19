"""Independent of IVTFF paragraph boundaries during source parsing.
Use them only after assigning a page and a token number.
"""
from pathlib import Path
import sys
T=Path(__file__).resolve().parent
sys.path.insert(0,str(T.parent))
from core import data,read,write,units,FILES,B,ROOT
from collections import Counter,defaultdict
from dataclasses import dataclass
import re,math
PILOT='AO'
def tbl(file,labels,records):write(T/(file+'.tsv'),labels,records)
def get(file):return read(T/(file+'.tsv'))
def pages():
    out={}
    for line in FILES['ZL'].read_text().splitlines():
        m=re.match('^<(f[^.,> ]+)> +<! (.*)',line)
        if not m:continue
        name,meta=m.groups()
        d=dict(re.findall(r'\$(.)=(.)',meta))
        if 'Q' in d:out[name]=d
    return out
@dataclass(slots=True)
class Line:
    id:str;page:str;quire:str;sheet:str;hand:str;lang:str;kind:str;para:bool;end:bool;first:bool;words:list
    def where(self,n):
        return ('top' if self.para else 'body')+('_first' if not n else '_inner')
def corpus(ed='ZL',split=True):
    info=pages();seen=set()
    a={}
    for w in read(B.parent/'stage61/out/manuscript.tsv'):
        k,p=w['locus'],w['page']
        if not w[ed]:continue
        s=re.sub('<![^>]*>','',w[ed]).strip()
        a[k]=(p,s.startswith('<%>'),s.endswith('<$>'))
    result=[]
    for k,(kind,raw,s) in data(ed).items():
        p,start,end=a[k]
        desc=info[p];q=desc['Q']
        h=desc.get('H','-')
        if p=='f115r':h='2' if int(k.split('.')[1])<=12 else '3'
        words=re.split('[.,]' if split else r'\.',s if split else s.replace(',',''))
        first=p not in seen
        if kind in ('P0','P1'):seen.add(p)
        result.append(Line(k,p,q,q+desc.get('B','-'),h,desc.get('L','-'),kind,start,end,first,words))
    return result
def regular(seq):
    return [l for l in seq if l.kind in ('P0','P1')]
def main():
    for ed in FILES:
        lines=regular(corpus(ed));sample=[l for l in lines if l.quire in PILOT]
        print(ed,'pilot',len(sample),Counter(l.hand for l in sample))
        by=defaultdict(Counter)
        pairs=defaultdict(Counter)
        for l in sample:
            for n,w in enumerate(l.words):
                s=units(w,True)
                if '?' in s:continue
                for m in re.finditer(r'([pfkt])(e*)',s):
                    cat=l.where(n);pos=m.start();c=m[1];r=s[m.end():];a=r[:1] or '.'
                    by[cat][c]+=1;by[cat][c+m[2],a]+=1
                    if n:pairs[c+m[2]][s[:pos]+'_']+=1;pairs['.'+c+m[2]][r]+=1
        for cat,v in by.items():
            print(cat,[v[a] for a in 'pfkt'])
            print('       C   S   a   o   y   .')
            for g in ['p','f','k','t','ke','te','kee','tee']:
                print('%4s'%g,*['%3d'%v[g,a] for a in 'CSaoy.'])
        if ed=='ZL':
            for c in ('p','f','k','t','ke','te'):
                print(c,pairs[c].most_common(5),pairs['.'+c].most_common(7))
if __name__=='__main__':main()
