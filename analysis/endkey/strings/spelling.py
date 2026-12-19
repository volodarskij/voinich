"""Sensitivity to adding e for ae/oe and ci for ti before a vowel."""
from folio import *
import re
def forms(w,ci):
    # Keep the original and allow each occurrence to be simplified independently.
    pattern='[ao]e|ti(?=[aeiouy])' if ci else '[ao]e'
    hits=list(re.finditer(pattern,w))
    if not hits:return
    for i in range(1,1<<len(hits)):
        prev=0;out=''
        for j,h in enumerate(hits):
            if (i>>j)&1:
                out+=w[prev:h.start()]+('ci' if h.group()=='ti' else 'e')
                prev=h.end()
        yield out+w[prev:]
def expand(c,ci=True):
    a=set(c)
    for w in c:a.update(forms(w,ci))
    return a
def extend_t(c,v,rev):
    key=dict(zip(SIG,v));key['t']='|'
    probes='qotedy qoteeod oteedy oteody otey qotey qoty oteey'.split()
    fixed={}
    for w in probes:
        x=dec(w,key)
        if rev:x=x[::-1]
        l,r=x.split('|')
        fixed[w]=set(z[len(l):-len(r)] for z in c if len(z)>len(l)+len(r) and z.startswith(l) and z.endswith(r))
    all_t=sorted(set.intersection(*fixed.values()))
    head=[len(fixed[w]) for w in probes[:2]]
    return [*head,len(all_t),sum(t!=(key['k'][::-1] if rev else key['k']) for t in all_t),','.join(all_t[:6])]
def main():
    c=banks()
    result=[];keys=[];ex=[]
    for val,ci in [('union',None),('e',False),('e_ci',True)]:
        bank=set(c) if ci is None else expand(c,ci)
        print(val,len(bank),'tede',sorted(w for w in c if w=='tede' or ci is not None and 'tede' in forms(w,ci)),flush=True)
        for reverse in [False,True]:
            solutions=verify(bank,reverse=reverse)
            stages=[solutions]
            for i in (0,1,7):stages.append([(v,w) for v,w in stages[-1] if w[i] in bank])
            stages.append([(v,w) for v,w in stages[-1] if all(x in bank for x in w)])
            totals=[len(s) for s in stages]
            counts=[sum(v[3]!=v[4] for v,w in s) for s in stages]
            print(val,int(reverse),totals,counts,flush=True)
            result.extend([[val,len(bank),int(reverse),name,*t] for name,t in [('any',totals),('e_diff',counts)]])
            for v,w in stages[2]:
                n=sum(x in bank for x in w)
                ext=extend_t(bank,v,reverse)
                keys.append([val,int(reverse),*v,n,*ext])
                for s,t in zip(ORDER+LOCAL,w):ex.append([val,int(reverse),*v,s,t,int(t in c),int(t in bank)])
                print('seven',v,n,ext,flush=True)
    write('orthography.tsv','expansion bank reverse restriction base5 add_long both7 both8 all16',result)
    write('spelling_keys.tsv','expansion reverse '+' '.join(SIG)+' matches16 qotedy qoteeod T8 T8_diff example',keys)
    write('spelling_reads.tsv','expansion reverse '+' '.join(SIG)+' word reading original expanded',ex)
if __name__=='__main__':main()
