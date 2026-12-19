"""Period of written units. Symbols are never interpreted as sounds."""
import sys
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import read,write
LAB='f57v.3'
def streams():
    row=next(z for z in read('reading.tsv') if z['locus']==LAB)
    a={ed:row[ed] for ed in ('ZL','IT')}
    a.update({r['source']:r['text'] for r in read('historical.tsv') if r['locus']==LAB and r['source']!='H'})
    for k,t in a.items():
        yield k,[p for p in t.split() if p!='/']
    aa=list(a['ZL'].split())
    bb=[s for s in a['IT'].split() if s!='/']
    yield 'agreed_linear',[z if z==i else '?' for z,i in zip(aa,bb)]
def known(s):
    return not any(x in s for x in ('?',',','[',']','*'))
def run():
    report=[];allmatch=[];out=[];hidden=[]
    for src,words in streams():
        n=len(words)
        for circular in (True,False):
            mode='circle' if circular else 'line'
            results=[]
            for d in range(1,n//2+1):
                pairs=[(words[i],words[(i+d)%n]) for i in range(n if circular else n-d)]
                valid=[a==b for a,b in pairs if known(a) and known(b)]
                vals=(d,len(pairs),len(valid),sum(valid))
                results.append(vals);allmatch.append([src,n,mode,*vals])
            win=max(r[-1] for r in results)
            for d,npairs,nknown,score in results:
                if score==win or d==17:
                    report.append([src,n,mode,d,npairs,nknown,score,int(score==win)])
        # Only the first 68 positions (and without inserting a sign anywhere).
        if n<68:continue
        for i,s in enumerate(words):
            out.append([src,i+1,1+i//17,1+i%17,s,int(known(s))])
        for i,s in enumerate(words[:68]):
            others=Counter(t for j,t in enumerate(words[:68]) if j!=i and j%17==i%17 and known(t))
            guess=next((k for k,v in others.items() if v>=2),'')
            test='no_guess' if not guess else 'unclear' if not known(s) else ('match' if guess==s else 'mismatch')
            hidden.append([src,i+1,1+i//17,1+i%17,s,guess,test])
        print(src,Counter(r[-1] for r in hidden if r[0]==src))
    write('anchors/period_all.tsv','source n mode shift pairs clear equal',allmatch)
    write('anchors/period.tsv','source n mode shift pairs clear equal best',report)
    write('anchors/symbols.tsv','source index quarter column symbol clear',out)
    write('anchors/hidden.tsv','source index quarter column symbol predicted result',hidden)
if __name__=='__main__':run()
