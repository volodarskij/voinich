"""Frozen substitution, prior left-to-right word pairing, exact matching with arbitrary start."""
from corpus import *
import subprocess,tempfile
sys.path.insert(0,str(ROOT/'edit'))
import sanctus as prior
AKEY='ekoqydhclt';PKEY='sanctudomi'
BASEKEY=dict(zip(AKEY,PKEY))
def lines(edition='IT',trim='suffix',method='paired',data=None,include_short=False):
    if data is None:data=pages(edition)
    for p,r in data.items():
        s='';loc=[]
        for i,(row,words) in enumerate(r):
            if method=='direct':
                prev=['!']*len(words)
            else:
                if i==0:continue
                if method=='paired' and i%2!=0:continue
                if method=='other' and i%2==0:continue
                prev=r[i-1][1]
            for j,(u,v) in enumerate(zip(prev,words)):
                if not u or not v:
                    s+='|';loc.append('!');continue
                w=prior.cut(u,v)
                left=0
                if trim=='both':
                    while left<len(w) and left<len(u) and u[left]==w[left]:left+=1
                s+=w[left:]
                loc.extend(f'{row.name}:{j+1}.{g+1}' for g in range(left,len(w)))
        pos=0
        for seq in s.split('|'):
            if seq and (include_short or len(seq)>=8):yield p,seq[::-1],loc[pos:pos+len(seq)][::-1]
            pos+=len(seq)+1
def run(seq,books,key=BASEKEY):
    if not key:key={}
    with tempfile.TemporaryDirectory() as td:
        folder=Path(td)
        seqfile(folder/'s',seq);seqfile(folder/'b',books)
        proc=subprocess.Popen([B/'fixed',''.join(key),''.join(key.values()),folder/'s',folder/'b'],stdout=subprocess.PIPE)
        for row in proc.stdout:yield tuple(map(int,row.split()))
        assert proc.wait()==0
def check():
    rng=random.Random(6312211)
    for key in ({'a':'x','b':'y','c':'z'}, {},BASEKEY):
        a,b='abcdef','xyzwuv'
        if key==BASEKEY:a=AKEY[:6];b=PKEY[:6]
        seq=[''.join(rng.choices(a,k=rng.randint(1,40))) for _ in range(90)]
        books=[s.translate(str.maketrans(a,b)) for s in seq]+[''.join(rng.choices(b,k=15)) for _ in range(10)]
        found=list(run(seq,books,key))
        brute=[]
        for i,s in enumerate(seq):
            for j in range(len(s)-7):
                x=s[j:]
                for r,t in enumerate(books):
                    for z in range(len(t)-7):
                        n=prior.compatible(x,t[z:],key)
                        if n>=8:brute.append((i,j,r,z,n,sum(c in key for c in x[:n]),sum(c in key or c in x[:35] for c in x[35:min(n,59)])))
        assert sorted(found)==sorted(brute)
        print('independent pairs',len(brute),flush=True)
def matches(vs,lib):
    ref=list(lib.items())
    data=[(v,pg,s,pos) for v in vs for pg,s,pos in lines(v)]
    for i,j,r,t,n,assigned,pred in run((u[2] for u in data),lib.values()):
        v,pg,s,loc=data[i];src,b=ref[r]
        key=BASEKEY.copy();a=s[j:j+n];y=b[t:t+n]
        for c,ch in zip(a,y):assert key.setdefault(c,ch)==ch
        assert len(set(key.values()))==len(key)
        yield v,pg,loc[j],src,t,n,assigned,pred,a,y,prior.read(s[j+n:j+n+16],key),b[t+n:t+n+16]
def main(vs):
    old={r['source']:s for r,s in zip(read_tsv(OUT/'catalog.tsv'),(ROOT/'corpus/book.txt').read_text().splitlines()) if not r['source'].startswith('heb.')}
    lib=load_bank();lib.update(old)
    part=[s for s in lib.values() if 'sanctussanctussanctusdominus' in s]
    tsv(B/'formula.tsv','source offset next_65',[(k,s.index('sanctussanctussanctusdominus'),s.split('sanctussanctussanctusdominus',1)[1][:65]) for k,s in lib.items() if 'sanctussanctussanctusdominus' in s])
    seen='sanctussanctussanctusdominusdeus'
    known={seen[i:i+10] for i in range(len(seen)-9)}
    print('forms',len(part),'library',len(lib),sum(map(len,lib.values())),flush=True)
    ct=Counter();long=[];uniq=defaultdict(set);top={};best=defaultdict(int)
    for record in matches(vs,lib):
        v,p,addr,src,j,n,x,f,s,plain,after,more=record
        category='chant' if src.startswith('chant.') else 'old'
        if n>=12:long.append(record)
        shared=any(plain[i:i+10] in known for i in range(n-9))
        for mode,keep in [('any',1),('incipit',j==0)]:
            if not keep:continue
            for where,accept in [('all',1),('other',p!='f108r'),('new',p!='f108r' and not shared)]:
                if not accept:continue
                label=(v,category,mode,where)
                ct[label+(n,)]+=1
                if n>best[label]:best[label]=n;top[label]=record;uniq[label]=set()
                if n==best[label]:uniq[label].add(plain)
    cols='edition page entry source offset letters assigned forecast input matched next expected'
    tsv(B/'pairs12.tsv',cols,sorted(long,key=lambda x:(-x[5],x[:5])))
    tsv(B/'counts8.tsv','edition bank from scope length pairs',[(*l,c) for l,c in sorted(ct.items())])
    tsv(B/'maxima.tsv','edition bank from scope maximum readings '+' '.join(cols.split()[1:]),[(*k,best[k],len(uniq[k]),*top[k][1:]) for k in sorted(top)])
    for k in sorted(best):
        if k[2]=='any':print(k,best[k],top[k][2],top[k][9])
if __name__=='__main__':
    if 'check' in sys.argv:check()
    if 'read' in sys.argv:main(('IT','ZL','ZL+','IT+'))
