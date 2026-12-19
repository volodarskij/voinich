"""Exploratory sensitivity to feedback strength, after seeing the aggregate log losses."""
from predict import *
from grade import read as table, ids, prefix

def stability(source):
    rows=table('out/'+source+'.tsv')
    t=ids(table('private/truth.tsv'))
    if source=='test_strength':
        rows=[r for r in rows if t[r['id']]['method']=='none']
    keys=sorted({(r['lang'],r['id']) for r in rows})
    assert sorted(set(k[0] for k in keys))==['A','B']
    grid=[str(b or 'off') for b in SMOOTH]
    v={(r['id'],r['b']):float(r['bits']) for r in rows}
    x=np.array([[v[id,k] for k in grid] for lang,id in keys])
    rng=np.random.default_rng(945045)
    n=len(x)//2
    assert keys[n][0]=='B' and keys[n-1][0]=='A'
    indices=np.hstack([rng.integers(0,n,(10000,n)),rng.integers(n,2*n,(10000,n))])
    values=x[indices].sum(1)
    winners=values.argmin(1)
    d=values-values[:,grid.index('4'),None]
    return [dict(sample=source,b=b,wins=int((winners==j).sum()),
            low=np.quantile(d[:,j],.025),high=np.quantile(d[:,j],.975)) for j,b in enumerate(grid)]

def main():
    write(ROOT/'out/stability.tsv',stability('calibration')+stability('test_strength'))
    truth=ids(table('private/truth.tsv'))
    ps=[p for p in read(ROOT/'public/test.jsonl') if truth[p['id']]['method']=='interval']
    assert len(ps)==40
    grid=[]
    for page,c,y,d in batches(ps,{'author':[author()]},limit=700):
        pid=page['id']
        raw=d['author']
        h=history(c,y,raw)
        t=truth[pid]
        for b in SMOOTH:
            buf=interval(quantize(adjust(raw,h,b),c),y)
            n=8*(5+len(t['message'].encode()))
            lead=min(n,prefix(t['packet'],buf.hex()))
            grid.append(dict(id=pid,b=b or 'off',prefix=lead,
                        exact=int(checked(buf)==t['message']),stream=buf.hex()))
    write(ROOT/'out/grid.tsv',grid)
    for b in SMOOTH:
        ss=[r for r in grid if r['b']==(b or 'off')]
        print(b,sum(x['exact'] for x in ss),np.median([x['prefix'] for x in ss]))
if __name__=='__main__':main()
