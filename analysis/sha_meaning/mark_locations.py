"""Physical marks in the final quire, independently of paragraph flags."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import math,csv
import cv2,numpy as np
from mark_rulers import PAGES,table,BASE,META
from loci import folio,SRC,raw
OLD=BASE.parent/'stage29/images'


def read(name,where=BASE):
    with (where/name).open(encoding='UTF-8') as fp:
        return list(csv.DictReader(fp,delimiter='\t'))


def positions():
    assert sha256((BASE/'mark_positions.txt').read_bytes()).hexdigest()==(BASE/'mark_positions.sha256').read_text().split()[0]
    groups={}
    for line in (BASE/'mark_positions.txt').read_text().splitlines():
        p,*fields=line.split()
        groups[p]=[]
        for xy in fields:
            x,y,label=xy.split(',')
            assert label in ('P','P?','R','D','S')
            groups[p].append((int(x),int(y),label))
        assert np.min(np.diff([r[1] for r in groups[p]]))>0
    assert list(groups)==PAGES
    return groups


def markers():
    old=defaultdict(list)
    for r in read('manual.tsv',OLD):old[r['scan']].append(r)
    result=[];verify=[];colors=[]
    for page,vals in positions().items():
        im=cv2.imread(str(SRC/'cache'/(page+'.jpg')))
        assert im.shape[:2]==(int(META[page]['height']),int(META[page]['width']))
        oid=META[page]['service'].split('/')[-1]
        earlier=old[oid]
        no=0;pattern=''
        for x,y,label in vals:
            center=im[y-5:y+6,x-5:x+6].astype(float)
            paper=np.percentile(im[y-76:y+77:3,x-76:x+77:3,1],80)
            b,g,r=np.mean(center,axis=(0,1))
            ratio=g/paper
            pred=int(ratio<.72)
            tiny=label=='S'
            if not tiny:
                no+=1
                dark=int(label[0] in 'RD')
                pattern+=str(dark)
                if earlier:
                    e=earlier[no-1]
                    verify.append([page,no,oid,x,y,dark,int(e['fill']),int(e['row']),int(e['nearest']),int(e['y'])])
            result.append((page,oid,META[page]['bifolio'],str(no) if not tiny else '2a',x,y,label,
                           dark if not tiny else '',int('?' not in label and not tiny),
                           *(round(float(a),4) for a in (g,r-g,paper,ratio)),pred))
        if earlier:assert len(earlier)==no
        colors.append((page,no,pattern,pattern.count('1'),pattern.count('0'),sum(x==y for x,y in zip(pattern,pattern[1:]))))
    table('markers.tsv','page scan bifolio number x y appearance class confident green red_minus_green paper ratio pixel',result)
    table('mark_compare.tsv','page number scan x y manual former row nearest old_y',verify)
    table('mark_pattern.tsv','page count pattern dark pale breaks',colors)
    assert len(verify)==107


def heights(page):
    f=folio(page)
    for k,t,para,box,line in f['lines']:
        assert t=='P'
        x=box[0]
        if line:
            a,b,u,v,h,use,xm,half,c0,c1,c2,axis=line
            if use:
                q=(u-xm)/half
                yy=c0+c1*q+c2*q*q-h*.5
            else:yy=a+b*u-h*.5
        else:yy=(box[1]+box[3])*.5
        yield k,round(yy,2),x,int(bool(line)),para


def align(a,b):
    # Minimum sum of absolute vertical errors. Each mark assigned once in order.
    costs=abs(a[:,None]-b[None,:])
    n,m=costs.shape
    assert n<=m
    dp=np.full((n+1,m+1),np.inf)
    dp[0,:]=0
    for i in range(1,n+1):
        for j in range(i,m+1):
            dp[i,j]=min(dp[i,j-1],dp[i-1,j-1]+costs[i-1,j-1])
    ids=[];i=n;j=m
    while i:
        if dp[i,j]!=dp[i,j-1]:ids.append(j-1);i-=1
        j-=1
    ids=ids[::-1]
    assert np.isclose(sum(costs[k,j] for k,j in enumerate(ids)),dp[n,m])
    return np.array(ids)


def map_lines():
    old={(r['page'],int(r['number'])):r for r in read('mark_compare.tsv')}
    groups=defaultdict(list)
    for r in read('markers.tsv'):
        if r['class']:groups[r['page']].append(r)
    positions=[];score=[];line_out=[]
    for p in PAGES:
        lines=list(heights(p))
        a=np.array([int(r['y']) for r in groups[p]])
        b=np.array([r[1] for r in lines])
        spacing=float(np.median(np.diff(b)))
        costs=abs(a[:,None]-b[None,:])
        chosen=align(a,b)
        nearest=costs.argmin(axis=1)
        flags=np.array([int('<%>' in raw()[k]['ZL']) for k,y,x,l,z in lines])
        assert all(rows[4].split('para')[-1]==str(c) for rows,c in zip(lines,np.cumsum(flags)))
        starts=np.nonzero(flags)[0]
        counts=Counter()
        for i,(r,j,j0) in enumerate(zip(groups[p],chosen,nearest),1):
            k,base,x,method,para=lines[j]
            err=costs[i-1,j]
            second=np.sort(costs[i-1])[1]
            confidence=j==j0 and err<=spacing*.40 and second-err>=spacing*.25
            counts['conf']+=confidence
            counts['same']+=flags[j]
            counts['within1']+=min(abs(starts-j))<=1
            q=old.get((p,i),{})
            if q:
                counts['row']+=j+1==int(q['row'])
                counts['old_nearest']+=j+1==int(q['nearest'])
            positions.append([p,i,r['x'],r['y'],r['class'],k,j+1,j0+1,para,flags[j],
                              q.get('row',''),q.get('nearest',''),base,round(a[i-1]-base,2),
                              round(spacing,2),round(second-err,2),int(confidence)])
        for j,(k,y,x,method,para) in enumerate(lines):
            idx=np.flatnonzero(chosen==j)
            v=groups[p][idx[0]] if len(idx) else {}
            line_out.append([p,META[p]['bifolio'],k,j+1,x,y,method,para,flags[j],
                   v.get('number',''),v.get('class',''),int(j in nearest)])
        score.append([p,len(lines),len(a),len(starts),counts['same'],counts['within1'],
                      counts['conf'],int((chosen!=nearest).sum()),round(float(np.median(costs[np.arange(len(a)),chosen])),2),
                      round(float(spacing),2),counts['row'] if q else '',counts['old_nearest'] if q else ''])
    table('mark_rows.tsv','page number x y fill line ordinal closest paragraph start former former_geo center error spacing margin confident',positions)
    table('mark_lines.tsv','page bifolio line ordinal x center baseline paragraph start star fill nearest',line_out)
    table('mark_alignment.tsv','page lines stars paragraphs same within1 clear reassigned median_abs spacing former former_geo',score)
    print('Star counts',np.array([r[1:8] for r in score]).sum(axis=0).tolist())


if __name__=='__main__':
    markers()
    map_lines()
