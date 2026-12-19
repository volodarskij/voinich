"""Score independent answers after matching to geometric and visual readings of stars."""
from iv import B,read
from stars import text_features
from collections import defaultdict
import numpy as np, csv,hashlib
D=B/'transfer'
def table(f):
    return list(csv.DictReader((D/f).open(),delimiter='\t'))
def write(f,rows):
    with (D/f).open('w') as file:
        t=csv.DictWriter(file,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n')
        t.writeheader()
        t.writerows(rows)
def pair(seq,consistent):
    neg=[i for i,r in enumerate(seq) if i and not r['truth']]
    pairs=[]
    for i,r in enumerate(seq):
        if not i or not r['truth']:continue
        choices=[j for j in neg if seq[j]['prev']==r['prev'] and abs(seq[j]['n']-r['n'])<=1 and (not consistent or seq[j]['high']==r['high'])]
        if choices:
            j=min(choices,key=lambda j:(abs(i-j),j))
            neg.remove(j)
            pairs.append(dict(key=r['key'],same_high=consistent,star=r['loc'],other=seq[j]['loc'],score=(1+r['mid']-seq[j]['mid'])/2))
    return pairs
def stats(key,feat,page,a):
    x=sum(s['truth'] for s in a)
    hit=sum(s[feat]*s['truth'] for s in a)
    fp=sum(s[feat] for s in a)-hit
    return dict(key=key,rule=feat,page=page,hit=hit,stars=x,false=fp,without=len(a)-x,diff=round(hit/x-fp/(len(a)-x),5))
def main():
    assert hashlib.sha256((D/'trial/answer.tsv').read_bytes()).hexdigest()=='950204af951d291aff1f8a43fec2cf26f97cef83b430237d0d702e8633a7115d'
    a={r['id']:int(r['pred']) for r in table('trial/answer.tsv')}
    pred={r['loc']:a[r['id']] for r in table('index.tsv')}
    manual=defaultdict(list)
    for r in table('photos/manual.tsv'):manual[int(r['scan'])].append(r)
    summary,sol,matched=[],[],[]
    rows=read()
    for key in ('nearest','row'):
        pages={}
        poly=np.ones(1,dtype=np.int64)
        for k,g in sorted(manual.items()):
            j=k-1006260
            p='f'+str(106+j//2)+'rv'[j%2]
            z=[text_features(r) for r in rows if r.p==p and r.kind=='P0']
            assert len(z)==int(g[0]['lines'])
            truth={int(r[key]):r for r in g}
            assert len(truth)==len(g)
            for i,r in enumerate(z):
                assert pred[r['loc']]==r['mid']
                r.update(key=key,scan=k,row=i+1,truth=int(i+1 in truth),star_y=truth.get(i+1,{}).get('y','-'),
                         prev=int(i==0 or z[i-1]['n']<8),long=int(r['n']>=8))
            pages[p]=z
            sol.extend(z)
            for mode in (0,1):matched.extend(pair(z,mode))
            x=np.array([r['truth'] for r in z])
            y=np.array([r['mid'] for r in z])
            poly=np.convolve(poly,np.bincount([np.roll(x,i)@y for i in range(len(z))]))
        allrows=sum(pages.values(),[])
        for feat in ('mid','pf','prev','long','high'):
            for name,seq in list(pages.items())+[('all',allrows)]:
                r=stats(key,feat,name,seq)
                if feat=='mid' and name=='all':print('Rotation',key,'at_least',r['hit'],int(poly[r['hit']:].sum()),int(poly.sum()))
                summary.append(r)
    write('scored.tsv',sol)
    write('pairs.tsv',matched)
    write('summary.tsv',summary)
    for key in ('nearest','row'):
        for mode in (0,1):
            z=[r['score'] for r in matched if r['key']==key and r['same_high']==mode]
            print(key,mode,len(z),[z.count(v) for v in [1.,.5,0.]])
if __name__=='__main__':main()
