from experiment import *
from itertools import product
import json,zipfile

def read(path):
    with path.open() as f:return list(csv.DictReader(f,delimiter='\t'))
def extract():
    zrows={r.name:r for r in iv.read('ZL') if r.kind.startswith('P')}
    widths={}
    with zipfile.ZipFile(B.parent/'stage30/refs/explorer.zip') as archive:
        for name in sorted(archive.namelist()):
            if not re.search(r'/folio/f\d+[rv]\.json$',name):continue
            d=json.loads(archive.read(name))
            if d['panel'] is not None or d['shares_image_with']:continue
            ww=defaultdict(list)
            for w in d['words']:ww[d['lines'][w[1]][0]].append(w)
            for k,words in ww.items():
                if k not in zrows or len(words)!=len(zrows[k].words):continue
                for j,w in enumerate(words):
                    if w[2] and w[3]==w[4]==zrows[k].words[j] and w[7]==['T1']:
                        widths[k,j]=w[2][2]-w[2][0]
    for r in read(B/'agree/agreed.tsv'):
        j=int(r['zpos']);row=zrows[r['row']]
        assert row.words[j]==r['right']
        nxt=None
        if j+1<len(row.words) and row.words[j+1] and row.cuts[j]=='.':nxt=len(row.words[j+1])
        yield dict(**r,L=len(r['left']),R=len(r['right']),Q=int(r['next_q']),W=widths.get((r['row'],j)),R2=nxt)
def compare(rows,groups,mode):
    g=defaultdict(list)
    for r in rows:
        key=tuple(r[k] for k in ['q','page','key']+groups)
        g[key].append(r)
    pos=neg=tie=total=cells=0;byq=Counter();weight=0
    for (q,*_),items in g.items():
        a=[r[mode] for r in items if r['sh']=='1'];b=[r[mode] for r in items if r['sh']=='0']
        if not (a and b):continue
        for u,v in product(a,b):
            pos+=u>v;neg+=u<v;tie+=u==v
            byq[q]+=((u>v)-(u<v))*.5/len(items)
        cells+=1;weight+=len(a)*len(b)/len(items);total+=len(items)
    qq=sorted(byq)
    flips=np.array(list(product([-1,1],repeat=len(qq))),float)@np.array([byq[q]for q in qq])
    return dict(feature=mode,n=total,cells=cells,win=pos,loss=neg,tie=tie,score=round(.5+sum(byq.values())/weight,6),
                plus=sum(v>1e-10 for v in byq.values()),minus=sum(v< -1e-10 for v in byq.values()),
                pflip=round(np.mean(flips>=sum(byq.values())-1e-10),6))
def main():
    orig=list(extract());save('length_data.tsv',orig);out=[]
    for part,cols in [('all','RLQ'),('W','WR'),('R2','RR2')]:
        for where in [[],['rightthird'],['rightthird','next_q']]:
            for sel in ['all','outsideMT']:
                rows=[r for r in orig if (part=='all' or r[part]!=None) and (sel=='all' or r['q'] not in 'MT')]
                for mode in (cols if part!='R2' else ['R','R2']):
                    if mode=='Q' and 'next_q' in where:continue
                    out.append(dict(set=part,group='+'.join(where) or 'base',region=sel,**compare(rows,where,mode)))
    save('length.tsv',out)
    aux=[]
    for subset,features,mode in [('initial',['rightthird','next_q'],'R'),('strict',['rightthird','next_q'],'R'),
               ('not_last',['rightthird','next_q'],'R'),('fixed_length',['rightthird','next_q','length'],'W'),
               ('fixed_neighbor',['rightthird','right'],'W')]:
        rows=[r for r in orig if (mode!='W' or r['W'] is not None)
              and (subset!='strict' or r['same']=='1') and (subset!='initial' or r['single_initial']=='1')
              and (subset!='not_last' or int(r['zpos'])+1<int(r['zn']))]
        aux.append(dict(test=subset,**compare(rows,features,mode)))
    save('more.tsv',aux)
    same=defaultdict(list)
    for r in orig:
        if r['single_initial']=='1':
            same[r['page'],r['key'],r['rightthird'],r['next_q']].append(r)
    cards=[]
    for group in same.values():
        for a,b in product([i for i in group if i['sh']=='1'],[i for i in group if i['sh']=='0']):
            cards.append(dict(page=a['page'],sh=a['word'],shNext=a['right'],here=a['row']+' · '+a['zpos'],
                    ch=b['word'],chNext=b['right'],there=b['row']+' · '+b['zpos'],delta=a['R']-b['R']))
    assert [sum(t['delta']*s>0 for t in cards)for s in (1,-1)]==[149,96]
    save('cards.tsv',cards)
if __name__=='__main__':main()
