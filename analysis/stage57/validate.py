from automata import *
def verify(d):
    # Independent check: all states reachable and separation by finite suffixes.
    mat=d['trans'];seen={0};q=[0]
    for i in q:
        for j in mat[i]:
            if j not in seen:seen.add(j);q.append(j)
    assert len(seen)==d['states']
    final=set(d['final'])
    group=[int(i in final) for i in range(len(mat))]
    while len(set(group))<len(mat):
        split={}
        more=[split.setdefault((i in final,tuple(group[z] for z in row)),len(split)) for i,row in enumerate(mat)]
        assert len(split)>len(set(group))
        group=more
def variants(w):
    return {w[:i]+w[i+1]+w[i]+w[i+2:] for i in range(1,len(w)-2) if w[i]!=w[i+1]}
rows=list(csv.DictReader((D/'scores.tsv').open(),delimiter='\t'))
proposals=list(csv.DictReader((D/'proposals.tsv').open(),delimiter='\t'))
summary=tab('summary.tsv','book model min_states max_states new accepted coverage shuffled matched swap_n swap_real swap_fake top100 top1000')
hard=tab('swaps.tsv','fold book model words accepted variants mean_variant_acceptance')
refs=tab('hits.tsv','fold model rank word book address slot')
agg=defaultdict(Counter)
for j in range(3):
    train=vocab('ZL',j,True)
    obs={b:vocab(b,j) for b in books}
    known=set(train).union(*map(set,obs.values()))
    models=json.loads((D/f'fold{j}.json').read_text())['models']
    for d in models.values():verify(d)
    for book in books:
        loc=defaultdict(list)
        for r in books[book]:
            if fold[r.f]==j:
                for i,w in enumerate(r.words):loc[w].append((r.name,i+1))
        choices={w:sorted(variants(w)-known) for w in sorted(set(obs[book])-set(train)) if variants(w)-known}
        for name,d in models.items():
            n=len(choices);r=sum(accepts(d,w) for w in choices)
            m=sum(sum(accepts(d,v) for v in vv)/len(vv) for vv in choices.values())
            hard.writerow([j,book,name,n,r,sum(map(len,choices.values())),m/n])
            agg[book,name].update(dict(n=n,r=r,m=m))
        for row in proposals:
            if int(row['fold'])!=j:continue
            w=row['word']
            assert w not in train and len(loc[w])==int(row[book]) and accepts(models[row['model']],w)
            if int(row['rank'])<=100:
                for adr,i in loc[w]:refs.writerow([j,row['model'],row['rank'],w,book,adr,i])
for (b,k),a in agg.items():
    data=[r for r in rows if r['book']==b and r['model']==k]
    def total(key):return sum(int(r[key]) for r in data)
    states=[int(r['states']) for r in data]
    summary.writerow([b,k,min(states),max(states),total('new'),total('accepted'),total('accepted')/total('new'),total('scrambled')/total('eligible'),total('matched')/total('eligible'),a['n'],a['r']/a['n'],a['m']/a['n'],total('hit100')/300,total('hit1000')/3000])
