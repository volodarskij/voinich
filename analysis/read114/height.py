from pathlib import Path
import numpy as np,csv,zipfile,json,re
from collections import defaultdict
D=Path(__file__).resolve().parent
def read(n):
    with (D.parent/(n+'.tsv')).open() as f:return list(csv.DictReader(f,delimiter='\t'))
def save(n,h,r):
    with (D/(n+'.tsv')).open('w') as f:
        out=csv.writer(f,delimiter='\t');out.writerow(h.split());out.writerows(r)
def ll(x,n):return x*np.log2(np.maximum(1,x)/n)+(n-x)*np.log2(np.maximum(1,n-x)/n)
z=zipfile.ZipFile(D.parent/'stage30/refs/explorer.zip')
def fol(p):return json.loads(z.read('data/v1/folio/'+p+'.json'))
def height(l):
    if l[4] and l[4][0] is not None:
        a,b,u,v=l[4][:4];return a+b*(u+v)/2
    return (l[3][1]+l[3][3])/2
focus=['f113r','f113v','f114r','f114v']
def main():
    report=[];whole=[];lineout=[];ranks=[]
    for book in ['ZL','IT']:
        rng=np.random.default_rng(83)
        rows=read('modifiers/'+book);grid=read('grid16/'+book)
        by=defaultdict(list);ev=defaultdict(list)
        for g in grid:by[g['page']].append(g)
        for r in rows:ev[r['page'],r['line'],r['kind']].append(r['bit'])
        samples={};eligible={};heights=np.arange(.10,.901,.01)
        for p,lines in by.items():
            f=fol(p);loc={l[0].split('.')[1]:l for l in f['lines']}
            Y=np.array([height(loc[r['line']])/f['height'] if r['line'] in loc and loc[r['line']][3] else np.nan for r in lines])
            vals=[];blocks=[];start=0
            for y,g in zip(Y,lines):
                i=g['line'];start+=int(g['linked']=='0')
                blocks.append(start)
                d,q=[''.join(ev[p,i,k]) for k in 'DQ']
                vals.append([d.count('1'),len(d)])
                if p in focus:lineout.append([book,p,i,round(y,5),start,d,q,g['words']])
            v=np.array(vals);n=v[:,1].sum()
            if p in focus:
                for lo,hi in [(1,100),(1,22),(23,100)]:
                    a=[r for r in lines if lo<=int(r['line'])<=hi]
                    words=[w for r in a for w in r['words'].split() if w!='?']
                    t=''.join(words)
                    d,q=[''.join(''.join(ev[p,r['line'],k]) for r in a) for k in 'DQ']
                    whole.append([book,p,lo,min(hi,int(a[-1]['line'])),len(words),len(t),t.count('d'),sum(w[0]=='d' for w in words),sum(w[1:].count('d') for w in words),sum(w.endswith('daiin') and len(w)>5 for w in words),words.count('daiin'),d.count('1'),len(d),q.count('1'),len(q)])
            if n<16 or not np.isfinite(Y).all() or not re.fullmatch('f[0-9]+[rv]',p):continue
            if (np.diff(Y)<0).any():continue
            order=np.arange(len(v));perm=rng.random((2999,start+1))[:,blocks].argsort(1,kind='stable')
            a,c=v[np.vstack((order,perm))].cumsum(1).transpose(2,0,1)
            ok=(c>=8)&(c<=n-8);c=np.clip(c,1,n-1);m=a[0,-1]
            score=(ll(a,c)+ll(m-a,n-c)-ll(m,n))*np.sign(n*a-m*c)
            score[~ok]=0
            if not ok[0].any():continue
            j=np.abs(score[0]).argmax()
            report.append([book,p,n,lines[j]['line'],round(100*Y[j],2),round(100*Y[j+1],2),round(score[0,j],4),np.mean(abs(score).max(1)>=abs(score[0,j])-1e-8)])
            ind=Y.searchsorted(heights)-1
            eligible[p]=(ind>=0)&ok[0,ind]
            samples[p]=np.where(ind[None,:]>=0,score[:,ind],0)
        tests=[];mx=np.zeros(3000)
        for p,a in samples.items():
            if not p.endswith('r') or p[:-1]+'v' not in samples:continue
            b=samples[p[:-1]+'v']
            stat=np.maximum(0,np.minimum(a,b))
            reverse=np.maximum(0,np.minimum(-a,-b))
            if not (eligible[p]&eligible[p[:-1]+'v']).any():continue
            v=stat.max(1);mx=np.maximum(mx,np.maximum(v,reverse.max(1)))
            cuts=','.join(str(round(x*100)) for x in heights[stat[0]==v[0]]) if v[0] else '-'
            tests.append([book,p[:-1],cuts,v[0],np.mean(v>=v[0]-1e-9)])
        for row in tests:ranks.append(row+[np.mean(mx>=row[3]-1e-9)])
    save('sides','book page n cutAfter y1pct y2pct signedBits pSide',report)
    save('leaves','book leaf percent minBits pLeaf pMax',ranks)
    save('profiles','book page lo hi words chars allD firstD innerD longerDaiin daiin D1 Dn Q1 Qn',whole)
    save('lines','book page line height block D Q words',lineout)
if __name__=='__main__':main()
