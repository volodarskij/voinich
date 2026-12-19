"""Run label-permutation control on training data only."""
from core import *
from partition import columns,gf_candidates
from additional import extras,lateral

def control(num):
    rows=load(num)
    rng=Random(29000+int(num))
    rng.shuffle(rows)
    abc=gram(rows)
    hits,near,n=search(features(rows,abc),TRAIN)
    previous=search(lateral(rows),TRAIN)[0]
    groups=list(columns(rows,abc))+list(extras(rows,abc).items())
    partitions=defaultdict(list)
    for name,cols in groups:
        for msg,sol in gf_candidates(cols,TRAIN):
            partitions[msg].append((name,sol))
    print(num,n,'shuffled hits',len(hits),len(previous),len(partitions),flush=True)
    return dict(classes=n,hits=hits,previous=previous,groups=partitions)

if __name__=='__main__':
    data={num:control(num)for num in IDS}
    (BASE/'controls.json').write_text(json.dumps(data,indent=2))
