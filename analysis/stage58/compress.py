from pathlib import Path
import numpy as np,sys,csv,math,json
from collections import Counter,defaultdict
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage57'))
from automata import alphabet,books,fold,vocab,local,minimize,best,accepts
letters=alphabet+'$'
def tab(name,cols):
    f=(D/name).open('w')
    t=csv.writer(f,delimiter='\t',lineterminator='\n')
    t.writerow(cols.split())
    return t
def suffix(s,states):
    while s not in states:s=s[1:]
    return s
def events(train):
    d=defaultdict(Counter)
    for w,n in train.items():
        s='^'
        for c in w+'$':
            d[s][c]+=n
            s=(s+c)[-3:]
    return d
def greedy(train):
    # Adding a prefix-closed context redirects a subset of a single state's observations.
    d=events(train)
    candidates=sorted({s[i:] for s in d for i in range(len(s))})
    pool={s:np.array([d[s][c] for c in letters]) for s in d}
    states=['^','']
    table=np.arange(sum(map(sum,pool.values()))+1)
    log=table*np.log2(np.maximum(table,1))
    def entropy(a):return log[a.sum(1)]-log[a].sum(1)
    while len(states)<63:
        ids={s:i for i,s in enumerate(states)}
        cand=[s for s in candidates if s not in ids and s[:-1] in ids]
        index={s:i for i,s in enumerate(cand)}
        source=np.array([ids[suffix(s[1:],ids)] for s in cand])
        counts=np.zeros((len(states),20),int)
        new=np.zeros((len(cand),20),int)
        for s,z in pool.items():
            parent=suffix(s,ids)
            counts[ids[parent]]+=z
            for i in range(len(s)-len(parent)):
                if s[i:] in index:new[index[s[i:]]]+=z
        old=counts[source]
        gain=entropy(old)-entropy(old-new)-entropy(new)
        gain[(new.sum(1)==0)|((old-new).sum(1)==0)]=-np.inf
        q=int(gain.argmax())
        assert np.isfinite(gain[q])
        states.append(cand[q])
    return states
def graph_for(train,states):
    ids={s:i for i,s in enumerate(states)}
    counts=[Counter() for s in states]
    for s,cnt in events(train).items():counts[ids[suffix(s,ids)]].update(cnt)
    edges=[{c:ids[suffix(s+c,ids)] for c in sorted(cnt) if c!='$'} for s,cnt in zip(states,counts)]
    final={i for i,cnt in enumerate(counts) if cnt['$']}
    assert all(counts)
    return (edges,final),counts
def full(train):
    graph,cost=local(train,4)
    cnt=[Counter() for _ in graph[0]]
    for w,n in train.items():
        i=0
        for c in w:
            cnt[i][c]+=n;i=graph[0][i][c]
        cnt[i]['$']+=n
    return graph,cnt
def prepare(graph,counts):
    edges,final=graph
    costs=[{c:-math.log2(n/sum(row.values())) for c,n in row.items()} for row in counts]
    sm=[{c:-math.log2((row[c]+.1)/(sum(row.values())+2)) for c in letters} for row in counts]
    dest=defaultdict(Counter)
    for i,ed in enumerate(edges):
        for c,j in ed.items():dest[c][j]+=counts[i][c]
    escape={c:dest[c].most_common(1)[0][0] if dest[c] else 0 for c in alphabet}
    def loss(w):
        i=0;l=0.
        for c in w:
            l+=sm[i][c]
            i=edges[i].get(c,escape[c])
        return l+sm[i]['$']
    return costs,loss,escape
def rank(graph,costs,train):
    # Short strings are excluded equally for all candidate generators.
    e,f=graph
    ban=set(train)
    for c in alphabet:
        ban.add(c)
        for d in alphabet:ban.add(c+d)
    return best(graph,costs,ban,max(map(len,train)))
def variants(w):
    return {w[:i]+w[i+1]+w[i]+w[i+2:] for i in range(1,len(w)-2) if w[i]!=w[i+1]}
def main():
    report=tab('scores.tsv','fold book budget raw min_dfa n_symbols bits_per_symbol new accept control_n real_control fake_control pair_win hit100 hit1000')
    statesfile=tab('states.tsv','fold budget id context count top3')
    pred=tab('generated.tsv','fold budget rank word ZL IT')
    leaves=tab('leaf.tsv','fold book budget folio signs loss')
    refs=list(csv.DictReader((D.parent/'stage57/scores.tsv').open(),delimiter='\t'))
    for j in range(3):
        train=vocab('ZL',j,True)
        tests={b:vocab(b,j) for b in books}
        known=set(train).union(*(set(c) for c in tests.values()))
        new={b:sorted(set(t)-set(train)) for b,t in tests.items()}
        swaps={b:{w:sorted(variants(w)-known) for w in ws if variants(w)-known} for b,ws in new.items()}
        ordered=greedy(train)
        archive={}
        for limit in [8,16,32,64,0]:
            if limit:
                states=ordered[:limit-1]
                graph,counts=graph_for(train,states)
                for i,(s,cnt) in enumerate(zip(states,counts)):
                    statesfile.writerow([j,limit,i,s or '*',sum(cnt.values()),','.join(f'{c}={n}' for c,n in cnt.most_common(3))])
            else:graph,counts=full(train)
            costs,loss,escape=prepare(graph,counts)
            top=rank(graph,costs,train)
            d=minimize(graph)
            label=str(limit) if limit else 'full'
            assert len(top)==1000 and not set(top)&set(train)
            assert all(accepts(d,w) for w in list(train)+top)
            # Check the transition counts, including the end marker.
            verify=[Counter() for e in graph[0]]
            for w,n in train.items():
                state=0
                for c in w:
                    verify[state][c]+=n;state=graph[0][state][c]
                verify[state]['$']+=n
            assert verify==counts
            archive[label]=dict(contexts=states if limit else [],edges=graph[0],counts=counts,escape=escape,dfa=d)
            for i,w in enumerate(top,1):pred.writerow([j,label,i,w,tests['ZL'][w],tests['IT'][w]])
            for b,t in tests.items():
                ok=sum(accepts(d,w) for w in new[b])
                pairs=swaps[b]
                ir=sum(accepts(d,w) for w in pairs)
                fake=sum(sum(accepts(d,v) for v in vs)/len(vs) for vs in pairs.values())
                wins=sum(sum((loss(w)<loss(v))+.5*(loss(w)==loss(v)) for v in vs)/len(vs) for w,vs in pairs.items())
                per=defaultdict(Counter)
                for r in books[b]:
                    if fold[r.f]==j:per[r.f].update(w for w in r.words if len(w)>=3)
                total=length=0
                for f,z in per.items():
                    size=sum((len(w)+1)*n for w,n in z.items())
                    l=sum(loss(w)*n for w,n in z.items())
                    length+=size;total+=l
                    leaves.writerow([j,b,label,f,size,l])
                hits=[len(set(top[:k])&set(new[b])) for k in (100,1000)]
                if not limit:
                    ref=next(r for r in refs if r['model']=='gram4' and r['book']==b and int(r['fold'])==j)
                    assert [ok,*hits]==[int(ref[k]) for k in ['accepted','hit100','hit1000']]
                report.writerow([j,b,label,len(counts)+1,d['states'],length,total/length,len(new[b]),ok,len(pairs),ir,fake,wins,*hits])
                if b=='ZL':print(j,label,d['states'],round(total/length,4),ok,round(fake/len(pairs),3),hits)
        (D/f'fold{j}.json').write_text(json.dumps(archive,separators=(',',':')))
if __name__=='__main__':main()
