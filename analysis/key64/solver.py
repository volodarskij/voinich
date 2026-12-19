"""Binary stream adapter and independent Python scorer."""
from linguistic import *
import struct,subprocess,tempfile,time
def packet(i,seed,k,tr,ev,mask=31):
    return struct.pack('<6I',i,seed,k,len(tr),len(ev),mask)+tr+ev
def execute(queries,rounds=1800,restarts=3,threads=2):
    with tempfile.TemporaryFile() as inp:
        for record in queries:inp.write(packet(*record))
        inp.seek(0)
        cmd=[B/'recover',B/'models/scores.bin',str(rounds),str(restarts),str(threads),B/'models/noise.bin']
        proc=subprocess.Popen(cmd,stdin=inp,stdout=subprocess.PIPE)
        for line in proc.stdout:
            i,l,d,w,n,g,m,h,e,z,u,v=line.decode('ascii').split()
            yield int(i),ORDER[int(l)],int(d),''.join(ALPH[ORDER[int(l)]][ord(c)-97] for c in w),int(n),float(g),int(m),float(h),float(e),int(z),float(u),float(v)
        assert not proc.wait()
@lru_cache(None)
def logp(tag,tail=''):
    return np.load(B/f'models/{tag}{tail}.npy',mmap_mode='r')
def check(lang,code,data,tail=''):
    alphabet=ALPH[lang];k=len(alphabet)
    table=bytes.maketrans(bytes(range(len(code))),bytes(alphabet.index(x) for x in code))
    x=np.frombuffer(data.translate(table),dtype=np.uint8)
    if len(x)<5:return 0,-100,0
    idx=tokens(x,k,5)
    valid=np.ones(len(idx),dtype=bool)
    for j in range(5):valid&=x[j:j+len(idx)]<k
    good=idx[valid]
    if not len(good):return 0,-100,0
    n=np.bincount(good%k)/len(good)
    entropy=-sum(f*np.log2(f) for f in n if f>0)
    return len(good),entropy+logp(lang,tail)[good].mean(dtype=np.float64),entropy
def decode(code,data):
    return data.translate(bytes([ord(x) for x in code]+[124]*(256-len(code)))).decode('ascii')
def pilot(rounds,repeats):
    rng=random.Random(6465001);records=[];secret={}
    for lang in ORDER:
        abc=ALPH[lang];k=len(abc);text=source(lang)
        for n in (150,500,2000,8000):
            for err in (0,0.05,0.15):
                i=len(records);order=rng.choice((1,-1))
                code=''.join(rng.sample(abc,len(abc)))
                start=rng.randrange(len(text)-n-3000)
                data=text[start:start+n+3000];encrypted=encode(code,data).tobytes()
                obs=bytes(x if rng.random()>=err else rng.randrange(k) for x in encrypted)
                s,t=obs[:n][::order],obs[n:][::order]
                secret[i]=lang,start,err,order,code,encrypted[n:],data[n:],s,t
                records.append((i,rng.randrange(1<<32),k,s,t))
    results=list(execute(records,rounds,repeats))
    best={}
    for record in results:
        i,lang,sign,key,n,gt,m,gv,entropy,fresh,late,noise=record
        if i not in best or max(gv,noise)>max(best[i][7],best[i][-1]):best[i]=record
    res=[]
    for i,record in sorted(best.items()):
        lang,start,err,order,code,real,expected,tr,ev=secret[i]
        _,tag,d,key,n,gt,m,gv,entropy,fresh,late,noise=record
        n0,g0,e0=check(tag,key,tr[::d]);n1,g1,e1=check(tag,key,ev[::d])
        assert n0==n and n1==m and abs(g0-gt)<1e-6 and abs(g1-gv)<1e-6
        assert abs(check(tag,key,ev[::d],'_15')[1]-noise)<1e-6
        oracle=decode(key,real[::order*d])
        trial=decode(key,ev[::d])
        true_acc=sum(x==y for x,y in zip(expected,trial))/m if tag==lang else 0
        key_acc=sum(x==y for x,y in zip(expected,oracle))/len(real) if tag==lang else 0
        true_acc*=m/len(real)
        exact=sum(x==y for x,y in zip(key,code)) if tag==lang else 0
        res.append((i,lang,n+4,start,err,order,code,tag,d,key,gt,gv,round(true_acc,5),round(key_acc,5),exact,noise))
    name=f'pilot_noise_{rounds}_{repeats}'
    tsv(B/f'out/{name}.tsv','id language length start noise direction key inferred sign table training validation accuracy correct_key_mass signs noisy_gain',res)
    for x in (0,0.05,0.15):
        for n in (150,500,2000,8000):
            rows=[r for r in res if r[4]==x and r[2]==n]
            print(n,x,[(r[1],r[7],round(max(r[11],r[-1]),2),round(r[13],2)) for r in rows],flush=True)
if __name__=='__main__':pilot(*map(int,sys.argv[1:]))
