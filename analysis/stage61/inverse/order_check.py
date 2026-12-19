from exact import *


def main():
    original=json.loads(P.read_text())
    data=list(map(rows,original))
    plain,books=text('it')
    tokenize=model(list(it.chain.from_iterable(books)))[2]
    book=plain+books[0]
    source=list(map(tokenize,book))
    ref={signature(block) for _,block in windows(source,5)}
    ref.discard(None)
    blocks=[]
    for part in original:
        for record in part:
            cuts=[]
            a=[]
            for _,line in rows([record]):
                for valid,g in it.groupby(line,key=lambda w:w is not None):
                    if valid:
                        j=len(a)
                        a.extend(g)
                        cuts.append((j,len(a)))
                    else:
                        if len(a)>=5:
                            blocks.append((a,cuts))
                        a=[]
                        cuts=[]
            if len(a)>=5:
                blocks.append((a,cuts))
    assert sum(len(a)-4 for a,_ in blocks)==5133
    rng=random.Random(616)
    dist=co.Counter()
    for rep in range(500):
        hits=0
        for seq,cuts in blocks:
            a=list(seq)
            if rep:
                for start,end in cuts:
                    if end-start>=2:
                        a[start:end]=rng.sample(seq[start:end],end-start)
            for i,words in windows(a,5):
                if signature(words) in ref:
                    hits+=1
                    if not rep:
                        target=source[47964:47969]
                        k=dict(zip(it.chain.from_iterable(words),it.chain.from_iterable(target)))
                        assert all(tuple(k[c] for c in w)==t for w,t in zip(words,target))
                        print('Key',k)
                        assert i>=1 and i+5<len(seq)
                        for q,j in [(i-1,47963),(i+5,47969)]:
                            print('Neighbor',a[q],source[j])
                            assert len(a[q])!=len(source[j])
        if rep:
            dist[hits]+=1
        else:
            assert hits==1
    print('Count histogram',sorted(dist.items()))
    print('At least one hit',499-dist[0],'/ 499')


if __name__=='__main__':
    main()
