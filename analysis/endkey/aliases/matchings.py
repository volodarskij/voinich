"""Recover candidate double spellings by pairing rows of an anonymous matrix."""
from pairtests import observations,sources,P,S,write,g2,np
def matching(xs):
    if not xs:
        yield ()
    else:
        for i in range(1,len(xs)):
            for tail in matching(xs[1:i]+xs[i+1:]):
                yield ((xs[0],xs[i]),)+tail

pairs=list(matching(tuple(range(8))))
assert len(pairs)==len(set(pairs))==105

def costs(a):
    # G^2 equals twice the lost maximized log likelihood when merging.
    return g2(a[np.array(pairs)].reshape(-1,2,len(S))).reshape(len(pairs),4).sum(axis=1)
def desc(m):
    return '|'.join(P[i]+'+'+P[j] for i,j in m)
def main():
    rng=np.random.default_rng(64152)
    row=[];test=[]
    for name,lines in sources():
        a=np.zeros((8,len(S)),dtype=int)
        for _,_,_,i,j in observations(lines):a[i,j]+=1
        c=costs(a)
        if name=='open56':select=int(c.argmin())
        print(name,'best',desc(pairs[c.argmin()]),'training rank',1+int((c<c[select]-1e-10).sum()),'of',len(c))
        ranks=c.argsort().argsort()+1
        for i,m in enumerate(pairs):row.append([name,i,desc(m),int(ranks[i]),round(float(c[i]),5),int(i==select)])
        # The four distinct source distributions use one actual row apiece.
        # Split each observed count independently, then permute all eight codes.
        hits=[];wrong=[]
        for run in range(500):
            perm=rng.permutation(8)
            source=rng.choice(8,4,replace=False)
            h=np.zeros_like(a)
            frac=rng.binomial(a[source],.5)
            h[perm[::2]]=frac
            h[perm[1::2]]=a[source]-frac
            wanted={tuple(sorted((int(i),int(j)))) for i,j in zip(perm[::2],perm[1::2])}
            result=set(pairs[costs(h).argmin()])
            hits.append(len(result&wanted))
            wrong.append(len(wanted&set(pairs[rng.integers(105)])))
        test.append([name,len(hits),hits.count(4),sum(hits),sum(wrong)])
        print('synthetic',test[-1])
    write('matchings.tsv','source id pairing rank twice_loss chosen',row)
    write('matching_controls.tsv','source runs exact correct_pairs random_pairs',test)
if __name__=='__main__':main()
