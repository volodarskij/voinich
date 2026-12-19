"""Find addresses, never infer a gloss. Example: python3 locate.py aror sheey"""
import sys
from iv import *
def lookup(u,v):
    if not all(re.fullmatch('[a-z]+',w) for w in (u,v)):
        raise ValueError('Two lower-case, unambiguous EVA groups required.')
    raw=u+v
    output=[]
    for ed in FILES:
        rows=[a for a in read(ed) if a.kind[0]=='P']
        S={a.name for a in read(ed,join=True) if a.kind[0]=='P' and raw in a.words}
        output.append(S)
        print(ed,'P natural unit after joining commas',sorted(S))
        for cut in ['.',',']:
            print(ed,cut,sorted({a.name for a in rows for i,t in enumerate(a.cuts) if t==cut and a.words[i:i+2]==[u,v]}))
        print(ed,'one word, no comma',sorted({a.name for a in rows if raw in a.words}))
        types={}
        for a in read(ed,join=True):
            if a.kind[0]!='P':continue
            for w in a.words:
                if w and w!=raw:types.setdefault(w,set()).add(a.name)
        L=sorted(k for k in types if k.startswith(u) and 3<=len(k)-len(u)<=6)
        R=sorted(k for k in types if k.endswith(v) and 3<=len(k)-len(v)<=6)
        rs=sorted(((l,r) for l in L for r in R),key=lambda t:(abs(len(t[0])-len(raw))+abs(len(t[1])-len(raw)),t))
        if rs:
            l,r=rs[0]
            print(ed,'alternative construction',l,sorted(types[l]),'+',r,sorted(types[r]),'=>',raw)
    print('single matching address in both editions after joining weak boundaries:',min(output[0]) if len(output[0])==1 and output[0]==output[1] else '-')
if __name__=='__main__':
    if len(sys.argv)==3:lookup(*sys.argv[1:])
    elif len(sys.argv)==1:
        for form in ('aror sheey','oror sheey','otcheo daiin','oteeeon oiil'):
            print(form);lookup(*form.split())
    else:raise SystemExit('usage: python3 locate.py aror sheey')
