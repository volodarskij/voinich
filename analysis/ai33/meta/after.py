"""Exploratory error analysis after disclosure. Fixed classifier and sign scorer."""
from collections import Counter
import csv, json, random, sys
from itertools import combinations
import numpy as np
from make import HERE,CLASSES,AZ,blocks
from features import stats
from model import infer
from evaluate import output

sys.path.insert(0,str(HERE.parent/'blind/private'))
import generate as author


def recode(words,k,rng,uniform=False):
    # Intervene on code lengths, retaining exactly the original block segmentation.
    units,_=author.merge_pairs(words,k)
    if uniform:
        units=[[w[i:i+2] for i in range(0,len(w),2)] for w in words]
    ranks=Counter(c for row in units for c in row).most_common()
    alphabet=author.alphabet(rng)[:len(set(''.join(words)))]
    pairs=[u+v for u in alphabet for v in alphabet]
    rng.shuffle(pairs)
    if len(ranks)>len(pairs):
        return None
    code=dict(zip([a for a,_ in ranks],pairs))
    return [''.join(code[t] for t in w) for w in units]


def main():
    key=json.loads((author.HERE/'key.json').read_text())['answers']
    books={item['id']:[w for p in item['pages'] for line in p for w in line.split()]
           for item in map(json.loads,author.PUBLIC.read_text().splitlines())}
    corpora={name:author.corpus(name,num,lang)[1] for name,num,lang,*_ in author.WORKS}
    probes=[];summaries=[];vectors=[]
    for uid,k in sorted(key.items()):
        words=books[uid]
        if k['family']=='homo':
            decode=k['decode']
            pair,score,n=stats(words)[2]
            count=Counter(''.join(words))
            options=[''.join(sorted((a,b))) for a,b in combinations(AZ,2)
                     if count[a]>=45 and count[b]>=45 and a in decode and b in decode and decode[a]==decode[b]]
            probes.append(dict(id=uid,best=pair,similarity=score,correct=int(pair in options),
                               eligible=' '.join(options),expected=len(options)/n))
        if k['family']!='chunk':
            continue
        rng=random.Random(uid)
        plain=corpora[k['source']][k['start']:k['start']+len(words)]
        assert author.digest(' '.join(plain).encode())==k['plain_sha256']
        same_units=recode(plain,len(k['merges']),rng)
        own_units=blocks(rng,plain,author.alphabet(rng))[0]
        paired_a=recode(plain,len(k['merges']),random.Random('ab'+uid))
        paired_b=recode(plain,len(k['merges']),random.Random('ab'+uid),True)
        for style,w in [('original',words),('fixed_two',same_units),('own',own_units),('paired_bpe',paired_a),('paired_blocks',paired_b)]:
            if w is None or (style=='paired_bpe' and paired_b is None):
                continue
            vectors.append(stats(w)[0])
            summaries.append(dict(id=uid,variant=style,merges=len(k['merges']),
                                  ratio=len(''.join(w))/len(''.join(plain))))
    forecasts=infer(np.stack(vectors))['main']
    choices={r['id']:r['top'][0] for r in json.loads((HERE/'score_predictions.json').read_text())['rows']}
    for row,p in zip(summaries,forecasts):
        best=max(CLASSES,key=p.get)
        if row['variant']=='original':
            assert choices[row['id']]==best
        row.update(top=best,p_chunk=p['chunk'],accepted=1-p['reject'])
    output('after_pairs.tsv',probes)
    output('after_blocks.tsv',summaries)
    print('pairs',len(probes),'eligible',sum(bool(a['eligible']) for a in probes),'correct',
          sum(a['correct'] for a in probes),'expectation',sum(a['expected'] for a in probes))
    for variant in ('original','fixed_two','own','paired_bpe','paired_blocks'):
        data=[r for r in summaries if r['variant']==variant]
        print(variant,np.mean([r['ratio'] for r in data]),Counter(r['top'] for r in data),
              sum(r['accepted'] for r in data),sum(r['accepted'] for r in data if r['top']=='chunk'))

if __name__=='__main__':
    main()
