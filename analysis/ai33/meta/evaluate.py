"""Write the frozen predictions. Only blind/public/books.jsonl is accessible here."""
import csv, json, random, sys
from collections import defaultdict
import numpy as np
from make import HERE, ROOT, CLASSES
from model import infer,load
from features import stats


def output(path,rows):
    with (HERE/path).open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def real():
    sys.path.insert(0,str(ROOT/'analysis/stage31'))
    from iv import read
    books=[{r.name:r for r in read(k,join=True) if r.kind=='P0' and
            len(r.words)>=8 and all(r.words[:8])} for k in ['ZL','IT']]
    pages=defaultdict(list)
    for r in books[0].values():
        if r.name in books[1]:
            pages[r.p].append(r.name)
    keep=[p for p,v in pages.items() if len(v)>=12]
    assert len(keep)==50
    ids=[];vectors=[];loci=[]
    for group in range(3):
        part=keep[16*group:16*(group+1)]
        for p in part:
            loci.append(dict(group=group+1,page=p,lang=books[0][pages[p][0]].lang,
                             rows=' '.join(pages[p][:12])))
        for title,book in zip(('ZL','IT'),books):
            for variant in ('orig','shuffle'):
                words=[]
                rng=random.Random(330630+group)
                for p in part:
                    w=[w for name in pages[p][:12] for w in book[name].words[:8]]
                    if variant=='shuffle':
                        rng.shuffle(w)
                    words.extend(w)
                ids.append(f'{group+1}_{title}_{variant}')
                vectors.append(stats(words)[0])
    rows=[dict(id=i,**v) for i,v in zip(ids,infer(np.stack(vectors))['main'])]
    output('loci.tsv',loci)
    output('voynich.tsv',rows)


def blind():
    ids=[];vectors=[]
    path=HERE.parent/'blind/public/books.jsonl'
    for line in path.read_text().splitlines():
        trial=json.loads(line)
        ids.append(trial['id'])
        pages=trial['pages']
        assert len(pages)==16 and all(len(p)==12 for p in pages)
        assert all(len(line.split())==8 for p in pages for line in p)
        words=[w for p in pages for line in p for w in line.split()]
        vectors.append(stats(words)[0])
    assert len(set(ids))==len(ids)
    pred=infer(np.stack(vectors))
    for name,records in pred.items():
        rows=[]
        for i,v in zip(ids,records):
            rows.append(dict(id=i,**{k:v[k] for k in (*CLASSES,'reject')}))
        output('predictions.tsv' if name=='main' else f'{name}.tsv', rows)
    output('distance.tsv',[dict(id=i,pdist=v['pdist']) for i,v in zip(ids,pred['main'])])


def metrics(y,records):
    p=np.asarray([[a[k] for k in CLASSES] for a in records])
    y=np.asarray(y,dtype=int)
    keep=np.asarray([not a['reject'] for a in records])
    choice=p.argmax(1)
    other=(y==5)
    valid=~other
    fake=np.isin(y,[3,4])
    hit=(y==choice)
    bits=np.log2(5*p[valid,y[valid]])
    conf=np.zeros((5,5),dtype=int)
    np.add.at(conf,(y[valid],choice[valid]),1)
    return dict(n=int(valid.sum()),correct=int(hit[valid].sum()),balanced=float((np.diag(conf)/conf.sum(1)).mean()),
                mean_bits=float(bits.mean()),accepted=int((keep&valid).sum()),right=int((hit&keep).sum()),
                imitations=int(fake.sum()),false_message=int((keep&fake&(choice<3)).sum()),
                unknown=int(other.sum()),unknown_reject=int((other&~keep).sum()),confusion=conf.tolist())


def evaluate():
    report={}
    for split,name in [(2,'new_spans'),(3,'spanish')]:
        x,y,_,meta=load(split)
        pred=infer(x)
        result={k:metrics(y,v) for k,v in pred.items()}
        cases=[a for a in meta if a[3]=='aliases']
        monos=[a for a in meta if a[2]==0]
        result['aliased_signs']=dict(n=len(cases),eligible=sum(a[9]>0 for a in cases),
            correct=sum(a[8] for a in cases),random_expected=sum(a[9]/a[6] for a in cases),
            similarity=np.mean([a[5] for a in cases]),mono_similarity=np.mean([a[5] for a in monos]))
        report[name]=result
        output(name+'.tsv',[dict(seed=a[0],source=a[1],label=CLASSES[a[2]],rule=a[3],
             sign_pair=a[4],similarity=a[5],candidates=a[6],true_pairs=a[7],
             pair_hit=a[8],eligible_pairs=a[9],**b) for a,b in zip(meta,pred['main'])])
    (HERE/'scores.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':
    dict(real=real,blind=blind,internal=evaluate)[sys.argv[1]]()
