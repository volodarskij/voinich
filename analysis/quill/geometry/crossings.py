"""Conservative screening for possible crossings of a plume with other ink.
Boxes do not imply contacts. All locations relative to the original Yale image.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from lib import *
def both(a,b):
    if not (a and b):return ''
    return int(min(a[2],b[2])>max(a[0],b[0]) and min(a[3],b[3])>max(a[1],b[1]))
def records(d):
    W=d['words'];L=d['lines'];G=d['glyphs']; byrow,wg,gg=index(d)
    p=d['folio']
    for i,inds in byrow.items():
        line=L[i];valid=checkb(line)
        for j,k in enumerate(inds):
            w=W[k];gs=wg[k];spelling=''.join(G[m][1] for m in gs)
            for h,idx in enumerate(gs):
                g=G[idx];gl=g[1];b=g[2]
                if gl not in ['sh','ch']:continue
                level=int(shared(w) and spelling==w[3] and g[3]=='T1' and b is not None)
                row=dict(page=p,q=d['quire'],sheet=d['bifolio'],hand=d['hand'],lang=d['language'],
                    line=line[0],id=w[0],j=j+1,word=w[3],it=w[4],pos=h+1,idx=idx,g=gl,tier=g[3],
                    matched=level,initial=int(h==0),end=int(h==len(gs)-1),
                    hasnext=int(j+1<len(inds)),picture=int(photo(p).exists()),hasbox=int(bool(b)))
                blank=['x0','y0','x1','y1','H','base','height','up','upperpart','sameword','nearupper','next','nextstrict','prev','prevstrict','fwd','bwd','fwdBox','bwdBox','fwdH','bwdH','fwdTop','bwdTop','url']
                row.update({u:''for u in blank})
                if not b:
                    yield row;continue
                x,y,r,v=b;cx=(x+r)/2
                row.update(x0=x,y0=y,x1=r,y1=v,height=v-y,url=clipurl(d,(x-70,y-55,r+140,v+45)))
                H=line[4][4] if valid else 0
                cap=None
                if valid:
                    y0=base(line,cx);cap=[x,y,r,y0-H]
                    row.update(H=H,base=round(y0,1),up=round((y0-y)/H,4),upperpart=int(y<y0-H))
                    above=[m for m in gg.get(i-1,[]) if G[m][2]]
                    right=[m for m in gs[h+1:] if G[m][2]]
                    row['sameword']=' '.join(str(m) for m in right if both(cap,G[m][2]))
                    row['nearupper']=' '.join(str(m) for m in above if both(cap,G[m][2]))
                for drift,side,other in [(1,'fwd','next'),(-1,'bwd','prev')]:
                    if not (0<=j+drift<len(inds)):continue
                    otheridx=inds[j+drift];nb=W[otheridx];a=nb[2]
                    row[other]=nb[3]
                    row[other+'strict']=int(bool(a)and shared(nb) and nb[7]==['T1'])
                    if not a:continue
                    delta=a[0]-r if drift==1 else x-a[2]
                    row[side]=delta;row[side+'Box']=both(b,a)
                    if valid:
                        row[side+'H']=round(delta/H,5);row[side+'Top']=both(cap,a)
                yield row

def main():
    rows=[r for d in pages()for r in records(d)]
    tsv('geometry/windows.tsv',rows)
    stats=[]
    for gl in ['sh','ch']:
        for key in ['all','matched','initial','last']:
            group=[r for r in rows if r['g']==gl and (key=='all' or (r['matched'] and (key=='matched' or r['initial'if key=='initial' else 'end'])))]
            for drift,side,other in [(1,'fwd','next'),(-1,'bwd','prev')]:
                for strict in [0,1]:
                    g=[r for r in group if r[side]!='' and (not strict or r[other+'strict'])]
                    if not g:continue
                    hh=[r for r in g if r[side+'H']!='']
                    stats.append(dict(g=gl,subset=key,direction=side,adjacentT1=strict,
                        rows=len(group),boxed=sum(r['hasbox']for r in group),
                        pairs=len(g),pages=len(set(r['page'] for r in g)),withH=len(hh),min_gap=min(r[side]for r in g),
                        median=np.median([r[side]for r in g]),overlaps=sum(r[side+'Box']for r in g),
                        upper=sum(r[side+'Top'] for r in hh),tight=sum(r[side+'H']<=1 for r in hh),
                        sameword=sum(bool(r['sameword']) for r in hh),above=sum(bool(r['nearupper']) for r in hh)))
    tsv('geometry/gaps.tsv',stats)
    for r in stats[:16:2]:print(r)
    small=sorted([r for r in rows if r['g']=='sh' and r['fwdH']!=''],key=lambda x:x['fwdH'])
    tsv('geometry/close.tsv',small[:50])
    print('covered',Counter(r['picture'] for r in small),len(rows))
if __name__=='__main__':main()
