"""Specific ol shedy reversal on f78v.23–24; test local, persistent and context variants."""
from common import *
from anchor import mapping
def run():
    src=Index({k:''.join(ws) for k,ws in latin().items()})
    m=mapping()
    letter={c:src.bits(src.arr==k) for k,c in enumerate(ALPH)}
    data=read('ZL')
    full=[data[f'f78v.{k}'][1] for k in range(22,28)]
    out=[];matches=[]
    for context in ('all','target_only'):
        seq,rs,ev=tags(full)
        n=len(full[0]); end=len(full[1])+len(full[2])
        seq=seq[n:];rs=rs[n:]
        assert seq[5:8]==['ol','shedy','qokedy'] and seq[10:12]==['shedy','ol']
        if context=='target_only':
            rs=[r if j in (10,11) else (0,0) for j,r in enumerate(rs)]
        for name,rule in {**RULES,'later_rs':(1,0,True)}.items():
            fx=effects(seq,rs,rule)
            fixed=''.join(shift(m[w],d) if w in m else '.' for w,d in zip(seq,fx))
            mask=src.query(end,constraints(seq[:end],fx))
            for i,c in enumerate(fixed[:end]):
                if c!='.':mask&=letter[c]>>i
            best=0
            for pos in starts(mask):
                key=m.copy();result=[]
                for j,(w,d,a) in enumerate(zip(seq,fx,src.s[pos:])):
                    if a=='#':break
                    base=key.setdefault(w,shift(a,-d))
                    want=shift(base,d)
                    if want!=a:
                        result=[j+1,w,want,a];break
                assert not result or result[0]>end
                best=max(best,result[0]-1 if result else j)
                matches.append([context,name,*src.where(pos),src.s[pos:pos+end],*(result or ['','','',''])])
            out.append((context,name,fixed[:end],mask.bit_count(),best if mask else ''))
    write('second.tsv','triggers model forecast hits best_prefix',out)
    write('second_matches.tsv','triggers model book offset0 start first_miss group predicted actual',matches)
if __name__=='__main__':run()
