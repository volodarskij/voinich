"""Line-to-line reversals in the Voynich P records. Run with Python 3.10+ and NumPy 2."""
import csv, hashlib, re, sys
from collections import Counter, defaultdict
from itertools import combinations, product
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parents[1] / 'sha_repeats'))
import scan
N = 49999
SEED = 841561
TARGET = {'ol','shedy'}


def write(name, keys, rows):
    with (HERE/name).open('w', encoding='utf8', newline='') as f:
        out = csv.writer(f, delimiter='\t', lineterminator='\n')
        out.writerow(keys.split())
        out.writerows(rows)


def bigrams(words):
    return [(i,(a,b)) for i,(a,b) in enumerate(zip(words,words[1:]),1) if a and b and a!=b]


def compare(x,y):
    for (i,ab),(j,cd) in product(x,y):
        if ab==cd[::-1] or ab==cd:
            yield int(ab==cd),i,j,' '.join(ab),' '.join(cd)


def data(mode):
    rows = scan.read(mode)
    path = HERE.parents[2]/'data/ZL3b-n.txt' if mode[:2]=='ZL' else HERE.parents[1]/'stage27/IT2a-n.txt'
    # P records include fRos. Verify the TSV keeps the source order.
    names = [name for name,(k,w) in rows.items() if k.startswith('P')]
    if path.exists():
        orig = re.findall(r'^<(f\w+\.\d+),.P\w>',path.read_text(encoding='utf8'),re.M)
        assert names==orig
    pages=defaultdict(list)
    for name in names:
        pages[name.split('.')[0]].append(name)
    return rows,pages


def permutations(rng, values):
    return rng.permuted(np.broadcast_to(np.asarray(values,dtype=np.int16),(N,len(values))),axis=1)


def shuffle_words(rng, lines, sim):
    # Shuffle assignments of individual readable occurrences to readable slots.
    # Cache only word pairs that can actually match the other line.
    loc = []
    for line in lines:
        idx=defaultdict(list)
        for i,w in enumerate(line):
            if w:
                idx[w].append(i)
        loc.append(idx)
    prev = None
    expected = 0.
    for j in range(1,len(lines)):
        l,r = loc[j-1:j+1]
        shared = sorted(l.keys() & r.keys())
        if len(shared)<2:
            prev=None
            continue
        def slots(index):
            return sorted(i for occurs in index.values() for i in occurs)
        def likelihood(index):
            s=slots(index)
            return sum(b==a+1 for a,b in zip(s,s[1:])) / (len(s)*(len(s)-1))
        if prev is None:
            prev=permutations(rng,slots(l))
        curr=permutations(rng,slots(r))
        def counts(index,arr,a,b):
            pos={i:k for k,i in enumerate(slots(index))}
            return sum((arr[:,pos[i]]+1==arr[:,pos[j]]).astype(np.int16)
                       for i,j in product(index[a],index[b]))
        for a,b in combinations(shared,2):
            expected+=2*likelihood(l)*likelihood(r)*len(l[a])*len(l[b])*len(r[a])*len(r[b])
            ab,ba=counts(l,prev,a,b),counts(l,prev,b,a)
            ab2,ba2=counts(r,curr,a,b),counts(r,curr,b,a)
            sim[0]+=ab*ba2+ba*ab2
            sim[1]+=ab*ab2+ba*ba2
        prev=curr
    return expected


def analyze(mode):
    rows,pages=data(mode)
    info, matches, results, targets, freq = [],[],[],[],[]
    for name,(kind,line) in rows.items():
        for i,ab in bigrams(line):
            if set(ab)==TARGET:
                targets.append([mode,name,kind,i,' '.join(ab),' '.join(w or '?' for w in line)])
    rng=np.random.default_rng(SEED)
    subsets = ('all','no_f84')
    models = ('page','words','flip')
    sims={s:np.zeros((3,2,N),dtype=np.int32) for s in subsets}
    expected={s:np.zeros((3,2)) for s in subsets}
    observed={s:np.zeros(2,dtype=int) for s in subsets}
    for page,names in pages.items():
        lines=[rows[n][1] for n in names]
        pairs=list(map(bigrams,lines))
        n=len(names)
        weights={}
        for i,j in combinations(range(n),2):
            hits = list(compare(pairs[i],pairs[j]))
            if not hits: continue
            weights[i,j]=np.array([sum(h[0]==k for h in hits) for k in (0,1)])
            for k,x,y,ab,cd in hits:
                matches.append([mode,page,names[i],names[j],j-i,'RD'[k],x,y,ab,cd])
        edges = [w for (i,j),w in weights.items() if j==i+1]
        obs=sum(edges,np.zeros(2,dtype=int))
        total=sum(weights.values(),np.zeros(2,dtype=int))
        info.append([mode,page,n,n-1,*obs,*[sum(w[k]>0 for w in edges) for k in (0,1)],*total])
        sim=np.zeros((3,2,N),dtype=np.int32)
        if weights:
            rank=permutations(rng,range(n))
            for (i,j),w in weights.items():
                sim[0]+=w[:,None]*(abs(rank[:,i]-rank[:,j])==1)
            direction=rng.integers(2,size=(n,N),dtype=np.int8)
            for (i,j),w in weights.items():
                if j==i+1:
                    sim[2]+=np.where(direction[i]==direction[j],w[:,None],w[::-1,None])
        ew=shuffle_words(rng,lines,sim[1])
        for s in subsets:
            if s=='no_f84' and page.startswith('f84'): continue
            sims[s]+=sim
            expected[s]+=np.array([2*total/n,[ew,ew],[obs.sum()/2]*2])
            observed[s]+=obs
    for s in subsets:
        subset = [r for r in info if s=='all' or not r[1].startswith('f84')]
        assert np.all(sims[s][2].sum(axis=0)==observed[s].sum())
        for m,model in enumerate(models):
            for k,label in enumerate('RD'):
                v=sims[s][m,k]
                mu=expected[s][m,k]
                obs=observed[s][k]
                assert obs==sum(r[4+k] for r in subset)
                assert abs(v.mean()-mu)<7*v.std()/np.sqrt(N)+1e-8
                gt=(v>=obs).sum()
                lo,hi=np.quantile(v,[.025,.975],method='inverted_cdf')
                results.append([mode,s,model,label,len(subset),sum(r[2] for r in subset),
                                sum(r[3] for r in subset),obs,sum(r[6+k] for r in subset),
                                sum(r[4+k]>0 for r in subset),round(mu,6),round(v.mean(),6),
                                lo,hi,gt,N,(gt+1)/(N+1)])
                for val,count in sorted(Counter(v.tolist()).items()):
                    freq.append([mode,s,model,label,val,count])
    return info,matches,targets,results,freq


def main():
    for record in (HERE/'design.sha256').read_text().splitlines():
        digest,name=record.split()
        assert hashlib.sha256((HERE/name).read_bytes()).hexdigest()==digest
    assert bigrams(['a','a','','b','c','b'])==[(4,('b','c')),(5,('c','b'))]
    assert [r[0] for r in compare(bigrams(list('aba')),bigrams(list('ba')))]==[0,1]
    info,matches,targets,results,freq = [sum(items,[]) for items in zip(*(analyze(m) for m in scan.MODES))]
    write('pages.tsv','mode page P_lines transitions R D R_edges D_edges all_distances_R all_distances_D',info)
    header='mode page line1 line2 distance match slot1 slot2 bigram1 bigram2'
    write('all_distances.tsv',header,matches)
    write('adjacent.tsv',header,[r for r in matches if r[4]==1])
    write('ol_shedy.tsv','mode line kind slot bigram normalized',targets)
    write('summary.tsv','mode subset model match pages P_lines transitions events edges hit_pages expected mc_mean q025 q975 ge runs p_upper',results)
    write('distribution.tsv','mode subset model match value count',freq)


if __name__=='__main__':
    main()
