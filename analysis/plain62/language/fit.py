from common import *
import subprocess
from concurrent.futures import ThreadPoolExecutor


def solve(task):
    name,lang,reverse,train,validation=task
    lm,loss,_=model(lang)
    if reverse:
        train=[s[::-1] for s in train]
        validation=[s[::-1] for s in validation]
    g=np.bincount(np.concatenate([ids(s,3) for s in train]),minlength=K**3)
    payload=lm+''.join(f'{v//K//K} {v//K%K} {v%K} {g[v]}\n' for v in np.flatnonzero(g).tolist())
    output=subprocess.run([os.environ.get('ANNEAL','./anneal')],input=payload,
                          text=True,check=True,stdout=subprocess.PIPE)
    objective,*mapping=output.stdout.split()
    m=np.array(mapping,dtype=np.int32)
    assert sorted(m)==list(range(K))
    result=score([m[s] for s in validation],loss)
    return dict(rule=name,lang=lang,reverse=reverse,
                key=''.join(ABC[i] for i in m),**result)


def jobs(case):
    parts,_=sample(case)
    freq=freqs(case)
    for name in RULES:
        flows=[[encode(b,EVA) for b,_,_ in extract(lines,name,freq) if len(b)>=3]
               for lines in parts[:2]]
        for lang in LANGS:
            for reverse in [False,True]:
                yield name,lang,reverse,*flows


def run():
    winners={}
    for lang in LANGS:
        lm,loss,vocab=model(lang)
        print(lang,len(vocab),sum(vocab.values()),len(''.join(corpora()[1][lang])),flush=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        for case in CASES:
            rows=list(pool.map(solve,jobs(case)))
            write(rows,case+'_validation.tsv')
            winners[case]=max(rows,key=lambda r:r['gain'])
            print(case,winners[case],flush=True)
    Path('selected.json').write_text(json.dumps(winners,indent=2)+'\n')


if __name__=='__main__':
    run()
