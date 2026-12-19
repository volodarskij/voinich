"""Simultaneous lookup of a source, cipher family, shifts, direction and codebook."""
import csv, json, os, sys, re, hashlib, subprocess, itertools, tempfile, gzip, random, unicodedata, time
from pathlib import Path
from collections import defaultdict, Counter
from functools import lru_cache
D=Path(__file__).resolve().parent
A=D.parent
OUT=D/'out'
OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(A/'sha_repeats'))
from scan import read,words,SOURCE
AZ='abcdefghijklmnopqrstuvwxyz'
LAT='abcdefghiklmnopqrstuxyz'
HEB='אבגדהוזחטיכלמנסעפצקרשת'
EXE=Path(os.environ.get('JRS_ENGINE','/tmp/jrs-engine'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def tsv(p):
    with (D/p).open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f,delimiter='\t'))
def table(p,header,rows):
    with (OUT/p).open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(header.split());w.writerows(rows)
def norm(s):
    s=s.lower().replace('ß','ss').replace('æ','ae').replace('œ','oe').replace('ſ','s').replace('ł','l')
    return re.sub('[^a-z#]','',unicodedata.normalize('NFKD',s))
def category(k):
    if k.startswith('west.'):
        n=k[5:].split('@')[0]
        if n.startswith('macer'):return 'macer'
        return next((v for v in ['pliny','celsus','isidore','Dante'] if n.startswith(v)),'vulgate')
    return k.split('.')[0]
def core():
    meta=tsv(A/'delta63/out/catalog.tsv')
    texts=(A/'delta63/corpus/book.txt').read_text().splitlines()
    assert len(meta)==len(texts)
    for r,s in zip(meta,texts):
        assert hashlib.sha256(s.encode()).hexdigest()==r['sha256']
        if len(s)>=54:yield r['source'],s
def additions():
    for line in (D/'extra/books.jsonl').read_text().splitlines():
        r=json.loads(line);s=norm(r['text'])
        if r['lang']=='latin':s=s.replace('v','u').replace('j','i')
        for n,b in enumerate(s.split('#')):
            if len(b)>=54:yield 'extra_'+r['lang']+'.'+r['id']+'@'+str(n),b
    refs=(A.parent/'data/ref/latin.txt').read_text().split('The Classics Page')
    for i,raw in enumerate(refs[:5]):
        author=raw.split(':')[0].strip().lower()
        body=raw[raw.index(']')+1:raw.rindex(' '+author.capitalize()+' The Latin Library' if i!=4 else ' Seneca the Younger The Latin Library')]
        yield 'classics.'+author+str(i),norm(body).replace('#','').replace('v','u').replace('j','i')
    with gzip.open(A/'delta63/chant/data/extract.tsv.gz','rt') as f:
        for r in csv.DictReader(f,delimiter='\t'):
            if len(r['sequence'])>=54:yield 'chant.'+r['row'],r['sequence']
def controls():
    for lang in ['spanish','portuguese','german','english','french','polish','swedish','finnish']:
        s=(A.parent/'data/ref'/(lang+'.txt')).read_text()
        start=re.search(r'\*\*\* START OF .*?\*\*\*',s)
        end=re.search(r'\*\*\* END OF ',s)
        if start and end:yield 'control.'+lang,norm(s[start.end():end.start()]).replace('#','')
def native(lib,m):
    if m==22:
        return {k:s for k,s in lib.items() if category(k)=='heb'}
    if m==23:
        src={}
        for k,s in lib.items():
            if category(k) not in ['macer','pliny','isidore','celsus','vulgate','chant','extra_latin','classics']:continue
            for i,t in enumerate(re.split('[^'+LAT+']',s)):
                if len(t)>=54:src[k+':'+str(i)]=t.translate(str.maketrans(LAT,AZ[:23]))
        return src
    assert m==26;return lib

def marks(lines):
    last=set();counts=Counter();acc=defaultdict(lambda:[0,0]);out=[]
    for row,line in enumerate(lines):
        ev=[0]*len(line)
        for j,(x,y) in enumerate(zip(line,line[1:])):
            if x and y and x!=y and (y,x) in last:ev[j]=1
        for j,w in enumerate(line):
            i=len(out);u,v=ev[j],(ev[j-1] if j else 0)
            acc[w][0]+=u;acc[w][1]+=v
            out.append((i,row,i%2,row%2,counts[w],int(i%3==1),int(i%3==2),u,v,*acc[w],j))
            counts[w]+=1
        last=set(zip(line,line[1:]))
    return out
def edges(lines,n):
    m=marks(lines);first={};out=[]
    for j,w in enumerate(itertools.chain(*lines)):
        if j>=n+36:break
        if w and first.setdefault(w,j)!=j:
            i=first[w]
            out.append((i,j,*(x-y for x,y in zip(m[j],m[i]))))
    return out
def inputs(path,qs):
    with path.open('w') as f:
        for name,(lines,n) in qs.items():
            assert sum(map(len,lines))>=n+36
            ls=edges(lines,n);num=sum(r[1]<n for r in ls)
            print(name,num,n,36,len(ls),file=f)
            for x in ls:print(*x,file=f)
def compile_engine():
    subprocess.run(['g++','-O3','-march=native','-std=c++17','-fopenmp',str(D/'engine.cpp'),'-o',str(EXE)],check=True)
headers={'S':('summary','case length checks rules starts unique6 exact one_error with_tail passed longest'),
'H':('hits','case book offset0 dir rule a b errors available predetermined tail_errors passed'),
'B':('best','case checks_met book offset0 dir rule a b'),'T':('steps','case checks candidates')}
def search(qs,lib,stem,m=26,tolerant=False,compact=False):
    if not qs:return
    t=time.time()
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp);inputs(base/'queries',qs)
        with (base/'books').open('w') as f:
            for k,s in lib.items():print(k,s,file=f)
        run=subprocess.run([str(EXE),str(m),str(base/'books'),str(base/'queries'),str(int(tolerant)),str(int(compact))],env={**os.environ,'OMP_NUM_THREADS':os.environ.get('JRS_CORES','4')},stdout=subprocess.PIPE,text=True,check=True)
        parts=defaultdict(list)
        for z in run.stdout.splitlines():
            label,*v=z.split('\t')
            assert len(v)==len(headers[label][1].split())
            parts[label].append(v)
        for k,(suffix,fields) in headers.items():table(stem+'_'+suffix+'.tsv',fields,parts[k])
    print(stem,len(qs),'queries','secs',round(time.time()-t,2),'candidates',len(parts['H']),'passing',sum(int(r[-2]) for r in parts['S']),flush=True)
def sourcepart(t,p,n,d):
    if d==1:return t[p:p+n+36]
    return t[max(0,p-36):p+n][::-1]
def shifts(lines,name,a,b):
    pairs={'plain':(0,0),'position':(0,0),'line':(1,1),'column':(11,11),'parity':(2,2),'oddline':(3,3),'occurrence':(4,4),'period3':(5,6),'flip':(7,8),'carry':(9,10),'linepos':(1,0)}
    j,k=pairs[name];return [r[j]*a+r[k]*b for r in marks(lines)]
def audit(qs,lib,stem,m=26):
    out=[]
    for r in tsv(OUT/(stem+'_hits.tsv')):
        lines,n=qs[r['case']]
        d,p=int(r['dir']),int(r['offset0'])
        t=sourcepart(lib[r['book']],p,n,d)
        adds=shifts(lines,r['rule'],int(r['a']),int(r['b']))
        key={};bad=[];later=[];known=correct=0
        for j,(w,c,delta) in enumerate(zip(itertools.chain(*lines),t,adds)):
            if not w:continue
            val=(ord(c)-97-delta)%m
            fixed=key.setdefault(w,(val,j))
            if j>=n and fixed[1]<n:known+=1;correct+=int(fixed[0]==val)
            if fixed[0]!=val:(bad if j<n else later).append(j+1)
        assert [len(bad),len(t)-n,known,len(later)]==[int(r[k]) for k in ('errors','available','predetermined','tail_errors')],r
        assert int(r['passed'])==int(len(t)==n+36 and not later and known>=5)
        out.append([r['case'],r['book'],p,d,r['rule'],r['a'],r['b'],len(bad),bad[0] if bad else '',len(t)-n,known,correct,len(later),later[0] if later else '',r['passed'],t[:n],t[n:]])
    table(stem+'_audit.tsv','case book offset0 dir rule a b errors first_bad available predetermined correct later_errors first_later_bad passed fit tail',out)

def blind():
    f=D/'bench/samples.json'
    assert sha(f)=='92df925ebe8cc30502a5f2a6d9f1b338f5b23928b7257a2a4fed25b6ae28bc1b'
    qs={k:(lines,60) for k,lines in json.loads(f.read_text()).items()}
    lib=dict(core());search(qs,lib,'blind');audit(qs,lib,'blind')
    rows=tsv(OUT/'blind_audit.tsv');pred=[]
    for name in qs:
        passed=[r for r in rows if r['case']==name and r['passed']=='1' and not int(r['errors'])]
        if len(passed)==1:
            r=passed[0]
            pred.append([name,'source',r['book'],int(r['offset0'])-36*int(r['dir']=='-1'),r['dir'],r['rule'],r['a'],r['b'],r['fit']+r['tail']])
        else:pred.append([name,'ambiguous' if passed else 'reject',*['']*7])
    table('predictions.tsv','case answer book offset0 direction rule a b text',pred)
    print(Counter(r[1] for r in pred))
if __name__=='__main__':compile_engine();blind()
