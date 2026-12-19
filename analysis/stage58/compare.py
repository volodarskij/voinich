from compress import *
rng=np.random.default_rng(58)
def data(name):
    return list(csv.DictReader((D/name).open(),delimiter='\t'))
rows=data('scores.tsv')
leaves=data('leaf.tsv')
generated=data('generated.tsv')
summary=tab('summary.tsv','book model symbols loss diff_full low high new coverage real_control fake_control pair_win hit100 hit1000')
sensitivity=tab('sensitivity.tsv','book model pseudo_count loss')
contexts=tab('common.tsv','model shared_contexts count')
overlap=tab('overlap.tsv','book fold k common_hits compact_only full_only')
def tot(rows,key):return sum(float(r[key]) for r in rows)
def targets(b,k):
    return [r for r in leaves if r['book']==b and r['budget']==k]
for b in books:
    full=targets(b,'full')
    for k in ['8','16','32','64','full']:
        sub=[r for r in rows if r['book']==b and r['budget']==k]
        x=targets(b,k)
        assert [r['folio'] for r in x]==[r['folio'] for r in full]
        f=np.array([[float(r['loss'])-float(q['loss']),int(r['signs'])] for r,q in zip(x,full)])
        bs=f[rng.integers(len(f),size=(5000,len(f)))].sum(1)
        ci=np.percentile(bs[:,0]/bs[:,1],[2.5,97.5])
        T=lambda key:tot(sub,key)
        row=[b,k,int(T('n_symbols')),tot(x,'loss')/T('n_symbols'),tot(x,'loss')/T('n_symbols')-tot(full,'loss')/T('n_symbols'),*ci,int(T('new')),T('accept')/T('new'),*[T(c)/T('control_n') for c in ['real_control','fake_control','pair_win']],T('hit100')/3,T('hit1000')/3]
        summary.writerow(row)
        print(b,k,np.round(row[3:],4))
    for j in range(3):
        for n in [100,1000]:
            a,c=[{r['word'] for r in generated if r['fold']==str(j) and int(r['rank'])<=n and r['budget']==k and int(r[b])>0} for k in ['64','full']]
            overlap.writerow([b,j,n,len(a&c),len(a-c),len(c-a)])
models=[json.loads((D/f'fold{j}.json').read_text()) for j in range(3)]
for k in ['8','16','32','64']:
    common=set.intersection(*(set(model[k]['contexts']) for model in models))
    contexts.writerow([k,','.join(s or '*' for s in sorted(common,key=lambda s:(len(s),s))),len(common)])
# Held-out losses with the same five pseudo-counts per outgoing symbol.
for b in books:
    for k in ['64','full']:
        arr=np.array([.01,.03,.1,.3,1.])
        total=np.zeros(len(arr));n=0
        for j,model in enumerate(models):
            d=model[k]
            for w,m in vocab(b,j).items():
                i=0
                for c in w+'$':
                    counts=d['counts'][i]
                    total-=m*np.log2((counts.get(c,0)+arr)/(sum(counts.values())+20*arr))
                    n+=m
                    if c!='$':i=d['edges'][i].get(c,d['escape'][c])
        for a,v in zip(arr,total/n):sensitivity.writerow([b,k,a,v])
