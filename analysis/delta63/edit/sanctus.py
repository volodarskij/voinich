"""Re-read the two longer Sanctus-like strings in the explicit vertical transformation."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import *
sys.path.insert(0,str(ROOT/'projection'))
import anchored
B=Path(__file__).resolve().parent
key=dict(zip('ekoqydhclt','sanctudomi'))
assert ''.join(key[x] for x in 'ekoqydehclto')=='sanctusdomin'
k=''.join(key.get(c,'?') for c in ABC)
target='sanctus'*3+'dominusdeusomnipotensquierat'
def tail_len(a,b):
    n=0
    for x,y in zip(reversed(a),reversed(b)):
        if x!=y:break
        n+=1
    return n
def cut(u,v):return v[:len(v)-tail_len(u,v)]
def compatible(seq,goal,m=key):
    fixed=m.copy()
    for i,(c,t) in enumerate(zip(seq,goal)):
        if c in fixed and fixed[c]!=t or c not in fixed and t in fixed.values():return i
        fixed[c]=t
    return min(len(seq),len(goal))
def read(seq,m=key):return ''.join(m.get(c,'?') for c in seq)
def vertical(rows):
    for pg,ls in rows.items():
        s='';loc=[]
        for (u,prev),(r,words) in zip(ls,ls[1:]):
            for j,(a,b) in enumerate(zip(prev,words)):
                t=cut(a,b) if a and b else '|'
                s+=t
                loc.extend(f'{r.name}:{j+1}.{i+1}' for i in range(len(t)))
        pos=0
        for seq in s.split('|'):
            if seq:yield pg,pos,seq,loc[pos:pos+len(seq)]
            pos+=len(seq)+1
def parallel(rows):
    base,words=next(r for r in rows['f108r'] if r[0].name=='f108r.49')
    assert words[:5]==['oteedy','lchedy','qokeedy','qokeedy','qokeo']
    for page,ps in rows.items():
        for r,q in ps:
            if len(q)<5 or not all(q[:5]) or r.name==base.name:continue
            bits=[cut(u,v) for u,v in zip(q,words[:5])]
            if len(bits[4])<4:s=''
            else:s=(''.join(bits[:4])+bits[4][:4])[::-1]
            n=compatible(s,target)
            yield (r.name,r.q,' '.join(q[:5]),' '.join(bits),n,s,read(s))
def extended(lib,data):
    # For plaintext letters that have a preimage, demand the exact sign. Others need new signs.
    from collections import defaultdict
    inv={y:x for x,y in key.items()}
    codes=defaultdict(list)
    def canon(s,book=False):
        seen={};result=[]
        for c in s:
            if book:z=inv.get(c)
            else:z=c if c in key else None
            result.append(z if z else seen.setdefault(c,len(seen)))
        return tuple(result)
    for p,o,q,loc in data:
        s=q[::-1]
        for j in range(len(q)-18):codes[canon(s[j:j+19])].append((p,loc[-j-1],s[j:j+180]))
    # Only western letters under this Latin key.
    for name,q in lib.items():
        if name.startswith('heb.'):continue
        for a in range(len(q)-18):
            for p,loc,s in codes.get(canon(q[a:a+19],True),()):
                n=compatible(s,q[a:a+180]);assert n>=19
                yield [p,loc,name,a,n,s[:n],q[a:a+n],read(s[n:n+12]),q[a+n:a+n+12]]
def main():
    lib=dict(zip((r['source'] for r in read_tsv(OUT/'catalog.tsv')),(ROOT/'corpus/book.txt').read_text().splitlines()))
    assert target in lib['west.Apocalypsis']
    options=dict(literal=target[26:],after_deletion=target[28:],mass='usdeussabaothplenisunt',lord='dominusdeus',sanctus=target)
    lines=[];transfer=[];summary=[];traces=[];overlap=[];verses=[];copies=[];matched=[]
    for v in ('ZL','IT','mix1','mix2','mix3'):
        rows=pages(v,0) if not v.startswith('mix') else pages('ZL',int(v[-1]))
        data=list(vertical(rows))
        for pg,o,s,loc in data:
            for i in range(len(s)):
                if s[i]!='e':continue
                q=s[i::-1]
                n=compatible(q,target)
                if n>=14:
                    copies.append((v,loc[i],n,q[:36],read(q[:36])))
            if v in ('ZL','IT') and pg=='f108r' and 'f108r.49:5.4' in loc:
                i=loc.index('f108r.49:5.4');q=s[i::-1];pos=loc[i::-1]
                assert compatible(q,target)==26,(v,q[:30])
                for j,(char,addr) in enumerate(zip(q[:50],pos)):
                    traces.append([v,j+1,addr,char,read(char),target[j:j+1],target[j-(j>26):j-(j>26)+1] if j!=26 else ''])
                for length in (0,26,29):
                    z=q[length:];plain=target[length-(length==29):][:24] if length else target[:26]
                    if length:plain=(lib['west.Apocalypsis'][7846+length-(length==29):])[:24]
                    err,used=anchored.simple_distance(plain,read(z))
                    overlap.append([v,length,plain,read(z[:len(plain)]),compatible(z,plain),err,used])
                if v=='ZL':assert compatible(q[:26]+q[27:],target)==28
        print(v,'max repeated',max((r[2] for r in copies if r[0]==v),default=0),'other',max((r[2] for r in copies if r[0]==v and not r[1].startswith('f108r.')),default=0),flush=True)
        if v.startswith('mix'):continue
        changes=list(parallel(rows))
        lines.extend([[v,*r] for r in changes])
        for scope in ('T','all'):
            group=[r for r in changes if scope=='all' or r[1]==scope]
            stats=[v,scope,len(group),sum(r[4]>=24 for r in group),sum(r[4]>=26 for r in group),sum(r[4]>=28 for r in group)]
            summary.append(stats);print(stats,flush=True)
        rest=[r for r in data if r[0]!='f108r']
        # concordance visits both orientations. Exact reversed direction is evaluated separately.
        for region,pool in [('other',rest),('all',data)]:
            for tag,t in options.items():
                winner=max((compatible(s[i::-1],t),loc[i],s[i::-1][:len(t)]) for p,o,s,loc in pool for i in range(len(s)))
                n,x,q=winner
                transfer.append([v,region,tag,t,n,x,q[:n],read(q[:n])])
        for ident,t in anchored.verses().items():
            # Small set of possible initial letters under the frozen key.
            inv={y:x for x,y in key.items()}
            lead=inv.get(t[0]) if t else ''
            viable=[lead] if lead else set(ABC)-key.keys()
            n=0;addr='';q=''
            for pg,o,s,loc in rest:
                for i,c in enumerate(s):
                    if c not in viable:continue
                    z=s[max(0,i-37):i+1][::-1]
                    l=compatible(z,t)
                    if l>n:n=l;addr=loc[i];q=z[:l]
            verses.append([v,ident,t[:38],n,addr,q,read(q)])
        matched.extend([[v,*r] for r in extended(lib,data)])
    for name,headers,output in [('above','edition upper quire reference retained prefix raw result',lines),
        ('shifts','edition scope alternatives at24 at26 at28',summary),('verses','edition verse target matched address eva read',verses),
        ('transfer','edition scope request target matched at input projected',transfer),('trace','edition position address input output target if_skip',traces),
        ('context','edition offset target projected match edits used',overlap),
        ('copies','edition at matched input projection',copies),('any','edition page at source offset length input reading after expected',matched)]:
        tsv(B/('sanctus_'+name+'.tsv'),headers,output)
if __name__=='__main__':main()
