"""Predictions from EVA alone, scored against two maps of physical stars."""
from iv import B,read
import re,math,csv
from collections import defaultdict
D=B/'images'
def stars():
    t=defaultdict(list)
    for x in csv.DictReader((D/'manual.tsv').open(),delimiter='\t'):
        i=int(x['scan'])-1006268
        p='f'+str(112+i//2)+'rv'[i%2]
        t[p].append(x)
    return t
def text_features(r):
    x=re.sub(r'\[.*?\]','?',r.raw).replace('<%>','').replace('{','')
    init=x[0]
    return dict(loc=r.name,init=init,high=int(init in 'ktpf'),pf=int(init in 'pf'),
                mid=int(bool(re.search('[pf]',' '.join(r.words[1:])))),n=len(r.words))
def table(name,rows):
    with (D/(name+'.tsv')).open('w') as out:
        t=csv.DictWriter(out,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n')
        t.writeheader()
        t.writerows(rows)
def test(seq,restrict,close,feat):
    remaining=[j for j,r in enumerate(seq) if j>0 and (not restrict or (r['init'].isalpha() and not r['high']))]
    neg=[j for j in remaining if not seq[j]['star']]
    records=[]
    for i in remaining:
        r=seq[i]
        if not r['star']:continue
        candidates=[j for j in neg if (seq[i-1]['n']<8)==(seq[j-1]['n']<8) and
                    (not close or abs(seq[i]['n']-seq[j]['n'])<=1)]
        if not candidates:continue
        j=min(candidates,key=lambda j:(abs(j-i),j))
        neg.remove(j)
        s=seq[j]
        records.append(dict(pos=r['loc'],neg=s['loc'],pos_value=r[feat],neg_value=s[feat],
                    pos_len=r['n'],neg_len=s['n'],pos_prev=seq[i-1]['n'],neg_prev=seq[j-1]['n'],
                    score=(1+r[feat]-s[feat])/2))
    return records
def main():
    manual=stars()
    outputs,comparisons,summary,colors=[],[],[],[]
    for ed in ['ZL','IT']:
        rs=read(ed)
        for key in ['row','nearest']:
            pages={}
            for p,g in manual.items():
                rows=[text_features(r) for r in rs if r.p==p and r.kind=='P0']
                assert len(rows)==int(g[0]['lines'])
                idx={int(s[key]):s for s in g}
                assert len(idx)==len(g)
                pages[p]=[dict(book=ed,map=key,row=i,**r,star=int(i in idx),fill=idx[i]['fill'] if i in idx else '-') for i,r in enumerate(rows,1)]
                outputs+=pages[p]
            sx=[r for l in pages.values() for r in l if r['star'] and r['fill']!='?']
            trans=[(a,b) for p in pages for a,b in zip(manual[p],manual[p][1:]) if '?' not in (a['fill'],b['fill'])]
            for f in ('mid','pf'):
                tn=[r for l in pages.values() for r in l if not r['star']]
                colors.append(dict(book=ed,map=key,feat=f,star_hit=sum(r[f] for r in sx),nstar=len(sx),nonstar_hit=sum(r[f] for r in tn),
                              n_nonstar=len(tn),filled_pred=sum(r[f] for r in sx if r['fill']=='1'),filled=sum(r['fill']=='1' for r in sx),
                              plain_pred=sum(r[f] for r in sx if r['fill']=='0'),plain=sum(r['fill']=='0' for r in sx),
                              accuracy=sum(r[f]==int(r['fill']) for r in sx),alternate=sum(a['fill']!=b['fill'] for a,b in trans),of=len(trans)))
            for name,restr,close,f in [('primary',1,0,'mid'),('strict_length',1,1,'mid'),('all',0,0,'mid'),('all_length',0,1,'mid'),('initial',0,0,'pf')]:
                records=[dict(book=ed,map=key,test=name,**pair) for seq in pages.values() for pair in test(seq,restr,close,f)]
                comparisons+=records
                w,t,l=[sum(x['score']==v for x in records) for v in (1,.5,0)]
                diff={str(i):sum(2*x['score']-1 for x in records if x['pos'].startswith('f'+str(i))) for i in range(112,116)}
                summary.append(dict(book=ed,map=key,test=name,n=len(records),wins=w,ties=t,loss=l,acc=round((w+t*.5)/max(1,len(records)),5),
                    p=round(sum(math.comb(w+l,i) for i in range(w,w+l+1))/2**(w+l),10),**diff))
    for key,rows in [('lines_scored',outputs),('pairs',comparisons),('results',summary),('colors',colors)]:table(key,rows)
if __name__=='__main__':main()
