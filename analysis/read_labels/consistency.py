"""Necessary condition for a deterministic label -> planet correspondence."""
from itertools import combinations, product
from common import np, group, read, sheet, write
from historical import GAP, PANELS, PLANETS, ORDER, TABLES, sequence

NAME = {a:k for k in ORDER for a in sequence(k) if a!=GAP}
SHEETS = {k:{sheet(p) for p in PANELS[k]} for k in ORDER}

def interpretations():
    out = []
    for mode,board in TABLES.items():
        for d,r,h in product((1,-1),(1,-1),range(30)):
            places = {}
            for k,sign in enumerate(ORDER):
                for i,loc in enumerate(sequence(sign,d,r)):
                    if loc!=GAP:
                        places[loc] = PLANETS[board[k,(h+i)%30]]
            out.append(((mode,d,r,h),places))
    assert len(out)==360
    return out

def samples():
    z,t = [{r.name:r for r in read(ed) if r.kind=='Lz' and all(r.words)}
           for ed in ('ZL','IT')]
    def firm(r):
        return ',' not in r.raw and all(c=='.' for c in r.cuts)
    common = {n:' '.join(r.words) for n,r in z.items() if n in t and firm(r) and firm(t[n]) and r.words==t[n].words}
    merged = {n:''.join(r.words) for n,r in z.items() if n in t and ''.join(r.words)==''.join(t[n].words)}
    yield 'strict', common, False
    yield 'strict_unrelated',common,True
    yield 'strict_8',{n:v for n,v in common.items() if NAME[n] not in ('Leo','Virgo')},False
    yield 'strict_8_unrelated',{n:v for n,v in common.items() if NAME[n] not in ('Leo','Virgo')},True
    yield 'strict_no_center',{n:v for n,v in common.items() if n!='f70v2.33'},False
    yield 'same_joined',merged,False
    for ed,book in [('ZL',z),('IT',t)]:
        yield ed,{n:' '.join(r.words) for n,r in book.items() if firm(r)},False
        yield ed+'_joined',{n:''.join(r.words) for n,r in book.items()},False

def graph(labels,unrelated):
    result = {}
    for w,places in group(labels,lambda n:labels[n]).items():
        pairs = [(a,b) for a,b in combinations(places,2) if not unrelated or
                 SHEETS[NAME[a]].isdisjoint(SHEETS[NAME[b]])]
        if pairs:
            result[w] = pairs
    return result

def exceptions(edges):
    """Minimum number of positions to remove to eliminate all clashes."""
    if not edges:
        return 0
    a,b = edges[0]
    return 1+min(exceptions([e for e in edges if v not in e]) for v in (a,b))

def minimal_cover(clash):
    # Each bit refers to one of the layout hypotheses. A single witness
    # pair rejects all assignments with a one in its mask.
    masks = [int.from_bytes(np.packbits(row),'big') for row in clash]
    all_bits = (1<<clash.shape[1])-1
    assert clash.shape[1]%8==0
    if not masks or np.any(~clash.any(axis=0)):
        return []
    order = sorted(range(len(masks)),key=lambda i:-masks[i].bit_count())
    def search(depth,base,rest):
        if not rest:
            return []
        if depth==0:
            return
        for n,i in enumerate(base):
            left = rest & ~masks[i]
            if left==rest:
                continue
            if depth==1 and left:
                continue
            path = search(depth-1,base[n+1:],left)
            if path is not None:
                return [i]+path
    for d in range(1,len(order)+1):
        chosen = search(d,order,all_bits)
        if chosen is not None:
            assert clash[chosen].any(axis=0).all()
            return chosen
    raise AssertionError('No witness set found')

def assess(tag,labels,unrelated,models):
    g = graph(labels,unrelated)
    pairs = [(w,a,b) for w,edges in g.items() for a,b in edges]
    clash = np.array([[assignment[a]!=assignment[b] for w,a,b in pairs] for _,assignment in models],bool).T
    violated = clash.sum(0)
    detail = []
    for i,(strategy,assignment) in enumerate(models):
        bad = [[(a,b) for a,b in edges if assignment[a]!=assignment[b]] for edges in g.values()]
        loss = sum(map(exceptions,bad))
        assert loss==0 if not violated[i] else loss>0
        detail.append([tag,*strategy,int(violated[i]),loss])
    cover = minimal_cover(clash)
    selected = []
    for i in cover:
        w,a,b = pairs[i]
        selected.append([tag,w,a,b,NAME[a],NAME[b],int(clash[i].sum())])
    evidence = []
    for j,(strategy,assignment) in enumerate(models):
        for i in cover:
            w,a,b = pairs[i]
            evidence.append([tag,*strategy,w,a,b,assignment[a],assignment[b],int(clash[i,j])])
    summary = [tag,len(labels),len(g),len(pairs),len(models),int((violated==0).sum()),
               int(violated.min()),min(r[-1] for r in detail),len(cover)]
    return summary,detail,selected,evidence

def main():
    models = interpretations()
    summaries,cases,chosen,cert = [],[],[],[]
    for tag,labels,unrelated in samples():
        head,rows,witness,proof = assess(tag,labels,unrelated,models)
        summaries.append(head)
        cases.extend(rows)
        chosen.extend(witness)
        cert.extend(proof)
    for k in [0,59,142,359]:
        assignments = models[k][1]
        generated = {x:'mock_'+y for x,y in assignments.items()}
        assert all(len({assignments[n] for n in group_})==1 for group_ in group(generated,generated.get).values())
        # Exercise the actual comparison on one fixed example per planet
        # and a few duplicates. Mask collisions unrelated to the test.
        names = [n for c in PLANETS for n in [a for a in generated if assignments[a]==c][:3]]
        mock = {n:generated[n] for n in names}
        check,rows,_,_ = assess('control',mock,False,models)
        assert rows[k][-2:]==[0,0] and check[5]>0 and max(r[-1] for r in rows)>0
    write('dictionary.tsv','sample usable repeated_types pairs trials exact min_pairs min_exceptions certificate',summaries)
    write('dictionary_trials.tsv','sample table order direction offset conflicts exceptions',cases)
    write('witness.tsv','sample same_label a b sign_a sign_b rejected',chosen)
    write('witness_trials.tsv','sample table order direction offset label a b planet_a planet_b conflict',cert)

if __name__=='__main__':
    main()
