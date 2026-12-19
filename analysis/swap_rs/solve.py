"""Blind answers. No access to fixture key or generator."""
from common import *

def solve():
    f=ROOT/'blind/samples.json'
    assert digest(f)=='8a1503b1d0330001bb5d87aec82d87a618fd8dad4c67c862cf12b1a5df5f3116'
    data=json.loads(f.read_text())
    idx=Index({k:''.join(ws) for k,ws in latin().items() if k.startswith('pliny_')})
    answers=[];detail=[]
    for key,lines in data.items():
        flat,roles,ev=tags(lines)
        assert len(flat)==64
        hits=[]
        for name in ['plain','flip']:
            fx=effects(flat,roles,RULES[name])
            links=constraints(flat,fx)
            seed=[c for c in links if c[1]<32]
            prefix=idx.query(32,seed)
            full=idx.query(64,links)
            assert full & prefix == full
            detail.append((key,name,len(seed),len(links)-len(seed),prefix.bit_count(),full.bit_count()))
            for i in starts(full):
                book,off=idx.where(i);fragment=idx.s[i:i+64]
                dec={w:shift(c,-d) for w,c,d in zip(flat,fragment,fx)}
                assert ''.join(shift(dec[w],d) for w,d in zip(flat,fx))==fragment
                hits.append((name,book,off,fragment))
        answers.append((key,*(hits[0] if len(hits)==1 else ['reject' if not hits else 'ambiguous','','',''])))
    write('blind_counts.tsv','sample model first_links later_links starts32 starts64',detail)
    write('predictions.tsv','sample model book offset0 reading',answers)
    print(Counter(r[1] for r in answers))
if __name__=='__main__':solve()
