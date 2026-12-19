"""Estimate stroke continuity and space consumption. All inference clusters on bifolios."""
from common import *
from itertools import chain
import math

CHANNELS=['green','red','blue','background']
MOTION=['I1','I2','I3','I3end','I3restart','I1plain','I1shift','I6','I6distance','I6gap']

def adjust(d,raw):
    glyphs=d['glyphs']
    by=defaultdict(list)
    for i,ix in enumerate(raw[:,0]):by[glyphs[ix][1]].append(i)
    lower=raw[:,[2,1,3]].astype(float);upper=raw[:,[5,4,6]].astype(float)
    arr=np.c_[np.log((upper+1)/(lower+1)),np.log(upper[:,0]+1)]
    for g,ids in by.items():
        if len(ids)<5:arr[ids]=np.nan
        else:arr[ids]-=np.median(arr[ids],axis=0)
    if not np.any(np.isfinite(arr)):return {}
    scale=np.nanmedian(np.abs(arr),axis=0)*1.4826
    vals=np.clip(arr/np.maximum(.00001,scale),-3,3)
    return {int(i):a for i,a in zip(raw[:,0],vals) if np.isfinite(a).all()}

def strides(d,V):
    lines,_=index(d); gs=d['glyphs']; ws=d['words']; L=d['lines']
    per=defaultdict(list); readings={}
    for ix,v in V.items():per[gs[ix][0]].append(v)
    def flat(ids):return np.array(list(chain.from_iterable(per[u] for u in ids)))
    def label(i):return L[i][2]
    def entry(name,i,vals,extra='',weight=1):
        return dict(test=name,p=d['folio'],sheet=d['bifolio'],q=d['quire'],locus=L[i][0],
                    info=extra,weight=weight,**dict(zip(CHANNELS,vals)))
    for i,inds in lines.items():
        a=flat(inds)
        readings[i]=a
        if len(a)>=20:
            mid=len(a)//2
            start=a[:5].mean(axis=0)
            yield entry('I3',i,start-a[mid-2:mid+3].mean(axis=0))
            yield entry('I3end',i,start-a[-5:].mean(axis=0))
    for i,a in readings.items():
        b,c=readings.get(i-1),readings.get(i+1)
        if b is None or c is None or min(len(a),len(b),len(c))<10:continue
        if label(i) and label(i-1)==label(i)==label(i+1):
            yield entry('I2',i,a[-5:].mean(axis=0)*(c[:5].mean(axis=0)-b[:5].mean(axis=0)))
    slots=defaultdict(dict)
    for i,inds in lines.items():
        if len(inds)<2 or not label(i):continue
        gaps=[]
        for j,(u,v) in enumerate(zip(inds,inds[1:]),1):
            l,r=ws[u][8],ws[v][8]
            if l and r and r[0]-l[2]>=100:gaps.append((j,l[2],r[0]))
        if len(gaps)>1:continue
        tag='I1' if gaps else 'I1plain'
        if gaps:
            j,x,X=gaps[0]
        else:
            j=len(inds)//2; x,X=0,1000
            if not all(ws[u][8] for u in inds):continue
        a,b=flat(inds[:j]),flat(inds[j:])
        if min(len(a),len(b))<2:continue
        slots[tag][i]=(x,X,a[-5:].mean(axis=0),b[:5].mean(axis=0),j)
        if tag=='I1':yield entry('I3restart',i,b[:5].mean(axis=0)-a[-5:].mean(axis=0))
    for tag in ['I1','I1plain','I1shift']:
        slots1=slots['I1' if tag=='I1shift' else tag]; used=set()
        for i,(l,r,a,b,j) in slots1.items():
            n=i+(2 if tag=='I1shift' else 1)
            if i in used or n not in slots1 or label(i)!=label(n):continue
            u,v,c,e,k=slots1[n]
            if min(r,v)-max(l,u)<70:continue
            used.update([i,n])
            yield entry(tag,i,(a-c)*(b-e),f'{j}/{k}')
    # Compare identical glyph transitions inside and between words.
    groups=defaultdict(lambda:[[],[]])
    for ix in V:
        if ix+1 not in V:continue
        w,a,g=gs[ix][:3]; u,b,h=gs[ix+1][:3]
        i=ws[w][1]; line=L[i]
        if ws[u][1]!=i or not line[4] or not line[4][4] or u not in {w,w+1}:continue
        gap=(h[0]-g[2])/line[4][4]
        if not -.5<=gap<=3:continue
        x=(point(h)[0]-point(g)[0])/line[4][4]
        vals=np.abs(V[ix+1]-V[ix])
        groups['I6',a,b,0][int(w!=u)].append(vals)
        groups['I6distance',a,b,int(np.floor(2*x))][int(w!=u)].append(vals)
        if gap>=0:groups['I6gap',a,b,0][int(w!=u)].append(vals)
    for (tag,a,b,delta),(inside,outside) in groups.items():
        if not inside or not outside:continue
        n=len(inside);m=len(outside)
        yield entry(tag,next(iter(lines)),np.mean(outside,axis=0)-np.mean(inside,axis=0),
                    f'{a}|{b}|{delta}|{n}|{m}',n*m/(n+m))

def margins(d,strict=True):
    ws=d['words']; lines,gs=index(d)
    for i,inds in lines.items():
        ln=d['lines'][i]; z=ln[4]
        if not z or not z[4]:continue
        h=z[4]
        for j,k in enumerate(inds):
            w=ws[k]; text=w[3]
            if not good(text) or not w[8] or not gs[k]:continue
            if strict and w[4]!=text:continue
            if j>0 and text.startswith(('o','qo')): 
                has=int(text[0]=='q')
                if len(gs[k])>has and gs[k][has][1]=='o' and all(g[2] and g[3]=='T1' for g in gs[k][:1+has]):
                    left=gs[inds[j-1]]
                    if left and left[-1][2] and left[-1][3]=='T1':
                        cost=(gs[k][has][2][0]-gs[k][0][2][0])/h
                        gap=(gs[k][0][2][0]-left[-1][2][2])/h
                        if 0<=gap<=3 and (not has or (cost>0 and gs[k][0][1]=='q')):
                            yield ('I4',text[has:],has,gap,cost,left[-1][1],w[0])
            if j<len(inds)-1:
                has=int(text.endswith('y'))
                if has and len(text)==1:continue
                if len(gs[k])>has and all(g[2] and g[3]=='T1' for g in gs[k][-1-has:]):
                    right=gs[inds[j+1]]
                    if right and right[0][2] and right[0][3]=='T1':
                        cost=(gs[k][-1][2][2]-gs[k][-1-has][2][2])/h
                        gap=(right[0][2][0]-gs[k][-1][2][2])/h
                        if 0<=gap<=3 and (not has or (cost>0 and gs[k][-1][1]=='y')):
                            yield ('I5',text[:-1] if has else text,has,gap,cost,right[0][1],w[0])

def spacegroups(d):
    for strict in [True,False]:
        out=defaultdict(lambda:[[],[]])
        for test,key,has,gap,price,neighbor,who in margins(d,strict):
            for control in [False,True]:
                tag=test+('' if strict else 'ZL')+('exact' if control else '')
                out[tag,key,neighbor if control else '*'][has].append((gap,price,who))
        for (tag,key,adj),(absent,present) in out.items():
            if not absent or not present:continue
            n=len(absent);m=len(present)
            a=np.mean([v[0] for v in absent])
            b,c=np.mean([v[:2]for v in present],axis=0)
            yield dict(test=tag,p=d['folio'],sheet=d['bifolio'],q=d['quire'],key=key,
                       adj=adj,base=n,added=m,weight=n*m/(n+m),gap0=a,gap1=b,price=c,delta=a-b,
                       example0=absent[0][2],example1=present[0][2])

def bytag(rows):
    groups=defaultdict(list)
    for row in rows:groups[row['test']].append(row)
    return groups

def sums(rows,fn):
    out=Counter()
    for r in rows:out[r['sheet']]+=float(r['weight'])*fn(r)
    return out

def report(contrasts,spaces):
    ink=[];sp=[]
    for name,rows in bytag(contrasts).items():
        for ch in CHANNELS:
            z=sum(float(r['weight']) for r in rows)
            terms=sums(rows,lambda r:float(r[ch])/z)
            res=sign(name,terms.values(),904611,num=99999,n=len(rows),threshold=.1 if name=='I3' else 0)
            ink.append(dict(**res,channel=ch,sheets=len(terms),positive=sum(w>0 for w in terms.values()),
                           pos_rows=sum(float(r[ch])>0 for r in rows),ties=sum(float(r[ch])==0 for r in rows)))
    for name,rows in bytag(spaces).items():
        weights=sum(float(r['weight']) for r in rows)
        cost=sum(sums(rows,lambda r:float(r['price'])).values())
        delta=sum(sums(rows,lambda r:float(r['delta'])).values())
        terms=sums(rows,lambda r:(float(r['delta'])-.5*float(r['price']))/cost)
        res=sign(name,terms.values(),165101,num=99999,n=len(rows))
        sp.append(dict(**res,sheets=len(terms),base=sum(int(r['base']) for r in rows),
                       added=sum(int(r['added']) for r in rows),delta=delta/weights,price=cost/weights,fraction=delta/cost))
    save(B/'ink_tests.tsv',ink);save(B/'spaces.tsv',sp)
    for x in ink+sp:
        if x.get('channel','green')=='green':print(x)
def main():
    contrasts=[];spaces=[]
    z=np.load(B/'ink.npz')
    for d in pages():
        p=d['folio']
        if p in z:
            V=adjust(d,z[p])
            contrasts.extend(strides(d,V))
        spaces.extend(spacegroups(d))
    save(B/'pen_details.tsv',contrasts);save(B/'space_details.tsv',spaces)
    report(contrasts,spaces)
if __name__=='__main__':main()
