from paragraph import *

def compare(b):
    labels={r.name:int(r.end) for a in paragraphs(b) if len(a)>=3 for r in a[1:]}
    rows=collect(b)
    rng=np.random.default_rng(42)
    out=[]
    for f in families:
        for mode in ('page','position','length'):
            g=defaultdict(list)
            for r in rows:
                if r['f']!=f or r['line'] not in labels:continue
                k=(r['line'].split('.')[0],r['form'])
                if mode!='page':k+=(r['last'],min(5,r['j']))
                if mode=='length':k+=(r['length'],)
                g[k].append(r)
            pages=defaultdict(lambda:np.zeros(2))
            n=0
            for key,items in g.items():
                a,c=([r['z'] for r in items if labels[r['line']]==v] for v in [0,1])
                if not a or not c:continue
                w=len(a)*len(c)/len(items)
                pages[key[0]]+=np.array([w*(np.mean(c)-np.mean(a)),w])
                n+=len(items)
            if pages:
                t=np.array(list(pages.values()))
                s=rng.multinomial(len(t),np.full(len(t),1/len(t)),size=4999)@t
                lo,hi=np.quantile(s[:,0]/s[:,1],[.025,.975])
                out.append(dict(stream=f,control=mode,N=n,pages=len(t),difference=t[:,0].sum()/t[:,1].sum(),low=lo,high=hi))
    write(D/f'{b}-para-end.tsv',out)
if __name__=='__main__':
    for b in FILES:compare(b)
