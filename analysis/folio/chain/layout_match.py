from layout_test import *
def matched(book):
    g=defaultdict(list)
    lines={r['line']:r for r in load(D/f'{book}-layout-lines.tsv')}
    for r in collect(book):
        if r['line'] not in lines:continue
        l=lines[r['line']]
        g[l['page'],l['glyph'],r['f']].append((int(l['opening']),r['z']))
    rows=[]
    for (p,glyph,f),a in g.items():
        first,other=([v for j,v in a if j==i] for i in [1,0])
        if first and other:
            rows.append(dict(page=p,glyph=glyph,family=f,first=len(first),other=len(other),delta=np.mean(first)-np.mean(other)))
    write(D/f'{book}-layout-match.tsv',rows)
    for f in ('C','K'):
        r=[v for v in rows if v['family']==f]
        print(book,f,len(r),len(set(v['page'] for v in r)),np.average([v['delta'] for v in r],weights=[v['first']*v['other']/(v['first']+v['other']) for v in r]))
if __name__=='__main__':
    for b in FILES:matched(b)
