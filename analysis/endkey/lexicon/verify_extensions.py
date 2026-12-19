"""Check the exact shortcut against exhaustive 18P5 completions and rebuild all 16 switch states."""
from extendkey import *
from math import perm
import importlib.util
def main():
    bank0=latin();freq,med,_=collect()
    full=set(bank0)|set(freq)
    attest={w for w in med if med[w]}
    ks=dict(choices())
    group,buckets=setup()
    spec=importlib.util.spec_from_file_location('ref_extend',A/'sixprobe'/'flexible'/'extend.py')
    ref=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ref)
    for keyid,bank in [(0,full),(313,full),(2213,full),(1164,attest),(1365,attest),(1710,attest)]:
        k=ks[keyid]
        quick={name:v[:2] for name,v in zip(('types','tokens'),optimize(k,bank,group,buckets))}
        brute={name:[v[1],v[0]] for name,*v in ref.maximize(k,group,bank)}
        assert brute==quick,(brute,quick)
        print('verified',keyid,perm(18,5),quick,flush=True)
    add='okeey otedy qoky qoteedy'.split()
    rows=[]
    for mask in range(16):
        words=[tuple(re.findall('iin|ee|.',w)) for i,w in enumerate(add) if (mask>>i)&1]
        sel=[i for i,k in ks.items() if all(ek.decode(w,k) in full for w in words)]
        ms=[i for i in sel if all(ek.decode(w,ks[i]) in attest for w in SEEDS[:6]+words)]
        rows.append([mask,','.join(ek.name(w) for w in words),len(sel),len(ms),*([sel[0]]+[ek.decode(w,ks[sel[0]]) for w in SEEDS[:6]] if sel else ['']*7)])
    assert [rows[i][2] for i in (0,1,3,7,15)]==[2925,641,168,49,0]
    assert all(row[2] for row in rows[:-1])
    write('switches.tsv','mask extras keys medieval example_id '+' '.join(NAMES[:6]),rows)
    print('checked all 16 subsets including empty')
if __name__=='__main__':main()
