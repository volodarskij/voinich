"""Recompute the letter search. Run in stage61 with compiled ./stream."""
from corpus61 import *
from collections import Counter
import os, unicodedata, subprocess, random, bisect, itertools

def alphabetic(words,latin):
    for w in words:
        s=''.join(c for c in unicodedata.normalize('NFKD',w.lower()) if not unicodedata.combining(c))
        if latin:s=s.replace('j','i').replace('v','u')
        yield s if re.fullmatch('[a-z]+',s) else '#'

def source_data():
    bank=historic()
    s=(PROJECT/'data/ref/italian.txt').read_text()
    s=s[s.index('Nel mezzo del cammin'):s.index('*** END OF')]
    s=re.sub(r'(?im)^[ \t]*(?:canto [ivxlc]+\.?|purgatorio|paradiso)[ \t]*$','',s)
    bank['Dante']=tokens(s)
    groups={}
    for name,p in bank.items():
        for j,t in enumerate(''.join(alphabetic(p,name!='Dante')).split('#')):
            if len(t)>=47:groups[name+'@'+str(j)]=t
    return groups

def call(t,queries):
    lines=[t]
    for i,seq in enumerate(queries):
        ids={w:j for j,w in enumerate(dict.fromkeys(seq))}
        lines.append(' '.join(map(str,[i,len(seq)]+[ids[x] for x in seq])))
    p=subprocess.run([os.environ.get('STREAM_EXE',BASE/'stream')],input='\n'.join(lines)+'\n',text=True,capture_output=True,check=True)
    return [tuple(map(int,s.split())) for s in p.stdout.splitlines()]

def verify():
    from exact import costs
    rng=random.Random(610912)
    t='#'.join(''.join(rng.choices('abcdef',k=n)) for n in [51,115,87,176])
    qs=[]
    for j in range(65):
        q=list(t[52:167])
        a,b=rng.sample(range(3,len(q)-3),2)
        q[a]='a';q[b]='z'
        qs.append(q[j%27:len(q)-j%20])
    qs.extend([list(range(60)),list(range(47)),list('a'*76)])
    brute=[]
    for i,q in enumerate(qs):
        for j in range(len(q)-46):
            for k in range(len(t)-46):
                if '#' in t[k:k+47]: continue
                # all ints must be nonzero for costs()
                c=costs(list(map(str,q[j:j+47])),t[k:k+47])
                if c<=1:brute.append((i,j,k,c))
    fast=sorted(call(t,qs))
    assert fast==brute,(len(fast),len(brute),next(iter(set(fast)^set(brute)),None))
    print('brute',len(qs),len(fast),Counter(e for *_,e in fast),flush=True)

def manuscript(v,mode):
    regex=['.',r'c[ktpf]h|[cs]h|.',r'c[ktpf]h|[cs]h|i{1,3}n|ee+|.'][mode]
    for page,lines in book(v).items():
        seq,addr=stream(lines)
        for keep,block in itertools.groupby(zip(seq,addr),lambda t:bool(t[0])):
            if not keep:continue
            groups=[]; positions=[]
            for w,locus in block:
                a=re.findall(regex,w)
                groups.extend(a)
                positions.extend(f'{locus}.{j+1}' for j in range(len(a)))
            if len(groups)>=47:yield page,groups,positions

def run():
    data=source_data()
    t='#'.join(data.values())
    offsets=[]; names=list(data); start=0
    for s in data.values():
        offsets.append(start); start+=len(s)+1
    print('bank',len(data),len(t)-len(data)+1,sum(len(s)-46 for s in data.values()),flush=True)
    rng=random.Random(6178)
    q=[]; truth=[]
    for i in range(100):
        j=rng.choice([z for z,s in enumerate(data.values()) if len(s)>83])
        s=data[names[j]]
        k=rng.randrange(len(s)-82)
        encoded=[(a,rng.randrange(2)) for a in s[k:k+83]]
        delta=rng.randrange(37)
        if i%2:
            rep=[a for a in range(delta,delta+47) if encoded[delta:delta+47].count(encoded[a])>=2]
            ix=rng.choice(rep)
            encoded[ix]=next(x for x in encoded[delta:delta+47] if x[0]!=encoded[ix][0])
        q.append(encoded); truth.append((i,delta,offsets[j]+k+delta,i%2))
    hits=call(t,q)
    assert set(truth)<=set(hits)
    print('controls',len(truth),'of',len(q),flush=True)
    summary=[]; examples=[]
    for v in ['ZL','IT']:
        for mode in range(3):
            segments=list(manuscript(v,mode))
            for d in [1,-1]:
                qs=[a[::d] for _,a,_ in segments]
                found=call(t,qs)
                row=dict(v=v,mode=mode,d=d,segments=len(qs),windows=sum(len(a)-46 for a in qs),
                         exact=sum(e==0 for *_,e in found),one=sum(e==1 for *_,e in found))
                print(row,flush=True)
                summary.append(row)
                for i,j,k,c in found:
                    h=bisect.bisect_right(offsets,k)-1
                    page,_,addrs=segments[i]
                    query=qs[i]; target=data[names[h]]; offset=k-offsets[h]
                    counts=defaultdict(Counter)
                    for x,y in zip(query[j:j+47],target[offset:offset+47]): counts[x][y]+=1
                    key={x:r.most_common(1)[0][0] for x,r in counts.items()}
                    stat=[]
                    for step in [-32,47]:
                        a,b=j+step,offset+step
                        if min(a,b)<0 or len(query)<a+32 or len(target)<b+32:
                            stat.extend([-1,-1]);continue
                        pred=[key[x]==y for x,y in zip(query[a:a+32],target[b:b+32]) if x in key]
                        stat.extend([sum(pred),len(pred)])
                    examples.append([v,mode,d,page,addrs[::d][j],names[h],offset,c,*stat])
    save('stream.tsv',summary)
    keys='v mode direction page locus source position errors left left_n right right_n'.split()
    save('stream_hits.tsv',[dict(zip(keys,row)) for row in examples],keys)

if __name__=='__main__':
    if len(sys.argv)>1:verify()
    else:run()
