from pathlib import Path
import numpy as np,sys,csv,math,json,random,heapq
from collections import defaultdict,Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage56'))
from source import books,fold,split,abc
alphabet=abc[2:]
def tab(name,cols):
    f=(D/name).open('w')
    t=csv.writer(f,delimiter='\t',lineterminator='\n')
    t.writerow(cols.split())
    return t
def vocab(book,j,train=False):
    return Counter(w for r in books[book] if (fold[r.f]!=j)==train for w in r.words if len(w)>=3)
def trie(words):
    edges=[{}];final=set()
    for word in sorted(words):
        i=0
        for c in word:
            if c not in edges[i]:
                edges[i][c]=len(edges);edges.append({})
            i=edges[i][c]
        final.add(i)
    return edges,final
def minimize(graph):
    edges,final=graph
    n=len(edges);ids=np.arange(n+1)
    mat=np.full((n+1,len(alphabet)),n,int)
    for i,e in enumerate(edges):
        for c,j in e.items():mat[i,alphabet.index(c)]=j
    part=np.isin(ids,list(final)).astype(int)
    while True:
        lookup={};prev=part
        part=np.array([lookup.setdefault(row,len(lookup)) for row in np.column_stack((prev,prev[mat])).astype('<i4').view('V80').ravel().tolist()])
        if np.unique(part).size==np.unique(prev).size:break
    reps=np.unique(part,return_index=True)[1]
    trans=part[mat[reps]]
    assert part[0]==0 and np.array_equal(trans[part],part[mat])
    accept=np.unique(part[list(final)])
    assert np.array_equal(np.isin(part,accept),np.isin(ids,list(final)))
    return dict(raw=n+1,states=len(reps),dead=int(part[n]),final=accept.tolist(),trans=trans.tolist())
def accepts(d,w):
    i=0
    for c in w:i=d['trans'][i][alphabet.index(c)]
    return i in d['final']
def capacity(d,size=12):
    v=[1]+[0]*(d['states']-1);out=[]
    for _ in range(size):
        u=[0]*len(v)
        for i,k in enumerate(v):
            if k and i!=d['dead']:
                for j in d['trans'][i]:u[j]+=k
        v=u;out.append(sum(v[f] for f in d['final']))
    return out
def chain(train,how):
    g=defaultdict(lambda:[Counter(),Counter()])
    for w,n in train.items():
        a,b,c=split(w,how)
        p,q=g[len(w),b];p[a]+=n;q[c]+=n
    result={}
    for (l,b),(p,q) in g.items():
        z=sum(p.values())
        for a,count in p.items():
            for c,num in q.items():result[a+b+c]=count*num/z
    assert set(train)<=result.keys() and math.isclose(sum(result.values()),sum(train.values()))
    return result
def local(train,k):
    counts=defaultdict(Counter)
    for w,n in train.items():
        ctx='^'*(k-1)
        for c in w+'$':
            counts[ctx][c]+=n
            ctx=(ctx+c)[1:]
    nodes=[('^'*(k-1),0)];index={nodes[0]:0};edges=[];final=set();probs=[]
    for i,(ctx,l) in enumerate(nodes):
        ed={};e=counts[ctx]
        if l==3 and '$' in e:final.add(i)
        z=sum(e.values())
        probs.append({c:-math.log2(n/z) for c,n in e.items()})
        for c in sorted(e):
            if c=='$':continue
            u=((ctx+c)[1:],min(3,l+1))
            if u not in index:index[u]=len(nodes);nodes.append(u)
            ed[c]=index[u]
        edges.append(ed)
    return (edges,final),probs
def best(graph,costs,train,maxlen):
    edges,final=graph
    queue=[(0,'',0)];top=[]
    while queue and len(top)<1000:
        loss,w,i=heapq.heappop(queue)
        if i==-1:
            top.append(w);continue
        if i in final and w not in train:heapq.heappush(queue,(loss+costs[i]['$'],w,-1))
        if len(w)<maxlen:
            for c,j in edges[i].items():heapq.heappush(queue,(loss+costs[i][c],w+c,j))
    return top
def scrambled(test,known,rng):
    # One different arrangement per eligible type. Same length, endpoints and symbol counts.
    pairs=[]
    for w in sorted(test):
        if len(set(w[1:-1]))<2:continue
        for _ in range(60):
            v=w[0]+''.join(rng.sample(w[1:-1],len(w)-2))+w[-1]
            if v not in known:
                pairs.append((w,v));break
    return pairs
def main():
    out=tab('scores.tsv','fold book model states new accepted eligible matched scrambled hit100 hit1000')
    graphfile=tab('sizes.tsv','fold model raw states paths3to12 new3to12')
    proposals=tab('proposals.tsv','fold model rank word ZL IT')
    controls=tab('controls.tsv','fold book real rearranged')
    rng=random.Random(570)
    for j in range(3):
        train=vocab('ZL',j,True)
        tests={b:vocab(b,j) for b in books}
        new={b:set(t)-train.keys() for b,t in tests.items()}
        known=set(train).union(*[set(t) for t in tests.values()])
        pairs={b:scrambled(t,known,rng) for b,t in new.items()}
        for b,z in pairs.items():
            controls.writerows((j,b,w,v) for w,v in z)
        models={}
        def evaluate(name,graph,top,finite=None):
            model=minimize(graph)
            models[name]=model
            assert all(accepts(model,w) for w in train)
            assert all(w not in train and accepts(model,w) for w in top)
            assert len(set(top))==len(top)
            cap=capacity(model,max(map(len,train)))
            if finite is not None:assert sum(cap)==len(finite) and all(accepts(model,w) for w in finite)
            graphfile.writerow([j,name,model['raw'],model['states'],sum(cap[:12]),sum(cap[:12])-sum(len(w)<=12 for w in train)])
            for i,w in enumerate(top,1):proposals.writerow([j,name,i,w,tests['ZL'][w],tests['IT'][w]])
            for b,t in new.items():
                ok={w for w in t if accepts(model,w)}
                if finite is not None:assert ok==t.intersection(finite)
                out.writerow([j,b,name,model['states'],len(t),len(ok),len(pairs[b]),sum(w in ok for w,v in pairs[b]),sum(accepts(model,v) for w,v in pairs[b]),len(t.intersection(top[:100])),len(t.intersection(top))])
            print(j,name,model['states'],len(top))
        evaluate('dictionary',trie(train),[],train)
        for how in ['ends','thirds']:
            dist=chain(train,how)
            candidates=sorted(dist.keys()-train.keys(),key=lambda w:(-dist[w],w))
            evaluate(how,trie(dist),candidates[:1000],dist)
        for k in range(2,6):
            graph,costs=local(train,k)
            top=best(graph,costs,train,max(map(len,train)))
            evaluate('gram'+str(k),graph,top)
            if k==3:
                hybrid={w for w in dist if accepts(models['gram3'],w)}
                evaluate('hybrid',trie(hybrid),[w for w in candidates if w in hybrid][:1000],hybrid)
        (D/f'fold{j}.json').write_text(json.dumps(dict(alphabet=alphabet,models=models),separators=(',',':')))
if __name__=='__main__':main()
