"""Look for a single substitution plus nulls covering different folios."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from core import *
def claims(s):
    out={}
    for i,c in enumerate(s):
        if c=='?':continue
        out[ABC[i]]=c
        if c!='.':
            assert c not in out.values() or list(out.values()).count(c)==1 or c in ABC
            assert c.upper() not in out
            out[c.upper()]=ABC[i]
    return out
def merge(a,b):
    if any(v!=b.get(k,v) for k,v in a.items()):return None
    d=a|b
    return ''.join(d.get(x,'?') for x in ABC)
def search(rows):
    sign=defaultdict(int);value=defaultdict(int);groups=defaultdict(int);leaf=defaultdict(int)
    desc=[]
    for j,(page,d,k,source,y,t) in enumerate(rows):
        info=claims(k);desc.append(info)
        ok=(d,source.startswith('heb.'))
        pg=re.match('f[0-9]+|fRos',page)[0]
        focus=groups[ok]&~leaf[pg]
        for c,v in info.items():
            focus&=~(sign[c]^value[c,v])
            if not focus:break
        while focus:
            q=focus&(-focus);focus-=q
            i=q.bit_length()-1
            prev=rows[i]
            if prev[3]==source and abs(prev[4]-y)<19:continue
            both=merge(info,desc[i])
            assert both
            yield i,j,both
        b=1<<j;groups[ok]|=b;leaf[pg]|=b
        for c,v in info.items():sign[c]|=b;value[c,v]|=b
def prior(version):
    hits=read_tsv(OUT/f'{version}.raw.tsv')
    qs=(ROOT/f'corpus/{version}.txt').read_text().splitlines()
    ix=read_tsv(OUT/f'{version}_segments.tsv')
    lib=read_tsv(OUT/'catalog.tsv')
    texts=(ROOT/'corpus/book.txt').read_text().splitlines()
    rows=[];names=[]
    for j,r in enumerate(hits):
        z,d,i,end,b,y=map(int,list(r.values())[:6])
        q=qs[z][::d][i:end+1]
        alpha=set(q)
        key=''.join(v if ch in alpha else '?' for ch,v in zip(ABC,r['key']))
        name=lib[b]['source'];t=texts[b][y:y+19]
        assert len(t)==19 and ''.join(dict(zip(ABC,key))[c] for c in q).replace('.','')==t
        rows.append((ix[z]['page'],d,key,name,y,t))
        names.append((z,i,end,q))
    return rows,names
def common(a,b):
    for n in range(19,0,-1):
        for i in range(20-n):
            if a[i:i+n] in b:return n
    return 0
def check():
    rng=random.Random(632451)
    rows=[]
    for i in range(95):
        abc=list(ABC);rng.shuffle(abc)
        m=rng.sample('ABCDEFX',rng.randrange(2,6))
        read=dict(zip(m,'deocup'))
        key=dict(zip(abc[:len(m)],list('deocup')[:len(m)]))
        if i%3==0:key.update({c:'.' for c in abc[8:12]})
        rows.append(('f'+str(i%16)+'r',rng.choice([-1,1]),''.join(key.get(z,'?') for z in ABC),rng.choice(['heb.a','west.a','west.b']),rng.randint(0,100),''))
    rows.extend([('f99v',1,'ns?tu?am???c?do????','west.a',300,''),('f85r',1,'ns?tu?am???c?do????','west.b',470,'')])
    pairs=list(search(rows))
    want=[]
    for j,b in enumerate(rows):
        for i,a in enumerate(rows[:j]):
            if a[0][:-1]==b[0][:-1] or a[1]!=b[1] or a[3][:3]!=b[3][:3]:continue
            if a[3]==b[3] and abs(a[4]-b[4])<19:continue
            if any(x!=y and '?' not in (x,y) for x,y in zip(a[2],b[2])):continue
            comb=''.join(x if x!='?' else y for x,y in zip(a[2],b[2]))
            active=comb.replace('.','').replace('?','')
            if len(set(active))==len(active):want.append((i,j,comb))
    assert pairs==want and (95,96,rows[-1][2]) in pairs,(len(pairs),len(want))
    print('Shared key synthetic subset',len(pairs),flush=True)
def count(v):
    rows,names=prior(v);hits=[]
    for i,j,key in search(rows):
        a,b=rows[i],rows[j];n=common(a[-1],b[-1])
        hits.append((i,j,a[0],b[0],a[1],key,a[3],a[4],a[5],b[3],b[4],b[5],n,names[i][-1],names[j][-1]))
    tsv(v+'_shared.tsv','index1 index2 page1 page2 direction key src1 pos1 target1 src2 pos2 target2 common ms1 ms2',hits)
    print(v,len(hits),'different',sum(h[-3]<19 for h in hits),Counter(h[-3] for h in hits).most_common(10),flush=True)
    return (v,len(rows),len(hits),sum(h[-3]<19 for h in hits),sum(h[-3]<10 for h in hits))
if __name__=='__main__':
    check()
    tsv('shared.tsv','edition seeds pairs different below10',[count(v) for v in sys.argv[1:]])
