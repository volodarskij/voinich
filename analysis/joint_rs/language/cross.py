"""Exploratory transfer of the frozen shuffled key to the original held-out ZL."""
from score import *
samples,models,truth=load()
keys=list(csv.DictReader(open('keys.tsv'),delimiter='\t'))
rows=[]
for r in csv.DictReader(open('frozen.tsv'),delimiter='\t'):
    if r['sample'] not in ['ZL','shuffled']:continue
    tag=r['sample']
    fn=rules[r['feature']]
    sign=int(r['direction'])
    abc,p=models[r['source']]
    tbl=np.array([show(r['source'],abc).index(ch) for ch in r['key']])
    selected=[k for k in keys if k['sample']==tag]
    tr=np.array([int(k['count_train']) for k in selected])
    assert selected[-1]['class']=='*'
    lookup={k['class']:j for j,k in enumerate(selected)}
    rng=random.Random(941323)
    for i in [2,3]:
        lines=[[lookup.get(fn(w),47) for w in x[::sign]] for x in samples['ZL'][i]]
        gain=stats(tbl,p,tr,lines)[4]
        null=[]
        for _ in range(199):
            shuffled=[x[:1]+rng.sample(x[1:-1],len(x)-2)+x[-1:] if len(x)>3 else x for x in lines]
            null.append(stats(tbl,p,tr,shuffled)[4])
        rows.append((tag,parts[i],gain,np.mean(null),gain-np.mean(null),
                     (1+sum(n>=gain-1e-12 for n in null))/200))
tsv('cross','key_from ZL_part gain mean_permutation gap p',rows)
