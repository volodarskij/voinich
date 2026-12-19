from iv import B,read
import paths as p
from permutation.build import slots
import json
from collections import defaultdict
from itertools import combinations
def main():
    p.results,p.detail=[],[]
    pairs=[]
    for ed in ('ZL','IT'):
        rows=read(ed)
        d=p.pairdata(rows)
        M=p.maps(d['dot'])
        g=[r for r in d['gap'] if r[0]!='A']
        s={(r[4],r[5]) for r in g}
        for name,x in [('isolated',[r for r in g if all((r[4],r[5]+z) not in s for z in (-1,1))]),
                       ('first_only_overlap',[r for r in g if (r[4],r[5]-1) not in s]),
                       ('only_one',[r for grp in p.stacked(g,[4]).values() if len(grp)==1 for r in grp])]:
            p.run(ed+name,[(k,p.couple(grp,M[k[0]])) for k,grp in p.stacked(x,[0,1]).items()])
        for (page,a,w,b),grp in p.stacked(p.qdata(rows),[1,6,4,7]).items():
            if b and len({t[5] for t in grp})==2:
                for item in grp:pairs.append(dict(book=ed,page=page,loc=item[8],position=item[9],left=a,word='q'*item[5]+w,right=b))
    p.save('overlap.tsv',p.results)
    p.save('q_counter.tsv',pairs)
    z={r.name:(a[i],a[j]) for r,i,j,a in slots('ZL')}
    it={r.name:(a[i],a[j]) for r,i,j,a in slots('IT')}
    both=set(z)&set(it)
    print('Permutation slots ZL, IT, common, identical words, same bit',len(z),len(it),len(both),sum(z[j]==it[j] for j in both),sum((z[j][0]>z[j][1])==(it[j][0]>it[j][1]) for j in both))
    replies=json.loads((B/'permutation/public/answers.json').read_text())
    assert replies['a']['bits']==''.join(str(int(a>b)) for a,b in z.values())
    assert replies['c']['text']=='TURN THE PAGE AT SUNSET'
    assert sum(a!=b for a,b in zip(replies['c']['bits'],replies['a']['bits']))==53
    # All lexicographically earlier pairs absent even when repeats are restored.
    for r,i,j,a in slots('ZL'):
        for choose in (0,1):
            w=r.words[:]
            if choose:w[i],w[j]=w[j],w[i]
            assert next((x,y) for x,y in combinations(range(1,len(w)-1),2) if
                    w[x] and w[y] and w.count(w[x])==w.count(w[y])==1 and w[x]!=w[y] and
                    r.cuts[x-1:x+1]==r.cuts[y-1:y+1]==['.','.'] and len(w[x])==len(w[y])
                    and w[x][:2]==w[y][:2] and w[x][-2:]==w[y][-2:])==(i,j)
if __name__=='__main__':main()
