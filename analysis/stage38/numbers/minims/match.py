"""Cross-check aligned word labels against the two local IVTFF originals."""
import sys
import re
import zipfile
import json
from collections import Counter, defaultdict
from statistics import median
from inspect_minims import S, save, analyze
sys.dont_write_bytecode=True
sys.path.insert(0,str(S))
from iv import read

def label(w):
    m=re.fullmatch('da(i*)n',w or '')
    return len(m[1]) if m else None

def controls():
    ids={'f106r.16.w2','f102v2.21.w8','f55r.12.w4','f77r.33.w7','f14v.6.w10',
         'f32r.11.w3','f35r.11.w10','f38v.7.w8','f53v.4.w5',
         'f27r.2.w5','f27r.3.w10','f27r.5.w8','f27r.8.w10'}
    texts=[{r.name:r.words for r in read(b)} for b in ('ZL','IT')]
    with zipfile.ZipFile(S.parent/'stage30/refs/explorer.zip') as archive:
        for id in sorted(ids):
            data=json.loads(archive.read('data/v1/folio/'+id.split('.')[0]+'.json'))
            w=next(w for w in data['words'] if w[0]==id)
            assert all(w[i] in t[id.split('.w')[0]] for i,t in enumerate(texts,3))
            yield record(w,data,w[3].count('i'),w[4].count('i'))

def record(w,data,k,l):
    x,y,u,v=w[2]
    box=f'{x-14},{y-14},{u-x+28},{v-y+28}'
    # Give context where the automatically inferred box cuts through a word.
    if w[0]=='f89v2.19.w8': box='2310,2370,330,160'
    if w[0] in ('f53v.4.w5','f53v.4.w6'): box='1673,790,348,130'
    return dict(id=w[0],ZL=w[3],IT=w[4],kZL=k,kIT=l,width=u-x,
                tier=','.join(w[7]),url=data['service']+f'/{box}/full/0/default.jpg')

def matched():
    texts=[{r.name:r.words for r in read(b)} for b in ('ZL','IT')]
    counts=Counter()
    with zipfile.ZipFile(S.parent/'stage30/refs/explorer.zip') as archive:
        for path in sorted((S/'cache').glob('*.jpg')):
            data=json.loads(archive.read('data/v1/folio/'+path.stem+'.json'))
            by_line=defaultdict(list)
            for w in data['words']:
                by_line[w[0].split('.w')[0]].append(w)
            for loc,words in by_line.items():
                ok=all([w[i] for w in words if label(w[i]) is not None] ==
                       [w for w in t.get(loc,[]) if label(w) is not None]
                       for i,t in enumerate(texts,3))
                for w in words:
                    k,l=label(w[3]),label(w[4])
                    if None in (k,l):continue
                    if not ok:
                        counts['mismatch']+=1
                        continue
                    if w[2] is None:
                        counts['no_box']+=1
                        continue
                    counts['used']+=1
                    yield record(w,data,k,l)
    print(counts)

def main():
    data=list(matched())
    save('matched.tsv',data)
    more=list(controls())
    save('controls.tsv',more)
    lookup={r['id']:r for r in data+more}
    print('ZL,IT frequencies',Counter((r['kZL'],r['kIT']) for r in data))
    conflicts=[r for r in data if r['ZL']!=r['IT']]
    save('disagreements.tsv',conflicts)
    grouped=defaultdict(lambda:defaultdict(list))
    for r in data:
        if r['ZL']==r['IT'] and r['tier']=='T1':
            grouped[r['id'].split('.')[0]][r['kZL']].append(r['width'])
    pages=[]
    for page,g in grouped.items():
        for k in (0,1,2):
            if k in g and k+1 in g:
                a,b=median(g[k]),median(g[k+1])
                pages.append(dict(page=page,k=k,small=a,big=b,delta=b-a))
    save('width.tsv',pages)
    for k in (0,1,2):
        change=[p['delta'] for p in pages if p['k']==k]
        print(k,len(change),sum(x>0 for x in change),median(change))
    examples=[]
    scans=analyze()
    save('crossings.tsv',scans)
    for r in scans:
        examples.append({**lookup[r['id']],**r})
    save('examples.tsv',examples)
if __name__=='__main__': main()
