"""Read original JPEG intensities between nearby T1 glyphs. No image output."""
import csv,hashlib
from collections import Counter,defaultdict
from itertools import groupby
from statistics import median
import cv2,numpy as np
from qgap import META,events,blocks,stats,COLUMNS
from loci import BASE,SRC,folio,table,corpus
NAMES=('box','low','mid','high')
FRACTIONS=(.56,.68,.80)


def load_source(pg):
    v=META[pg];oid=v['service'].split('/')[-1]
    d=BASE.parent
    paths=[SRC/'cache'/f'{pg}.jpg',d/'stage34/hand/cache'/f'{pg}.jpg',
           d/'stage35/trace/scans'/f'{pg}.jpg',d/'vectors/scans'/f'{oid}.jpg']
    for path in paths:
        if not path.is_file():continue
        im=cv2.imread(str(path),cv2.IMREAD_GRAYSCALE)
        if im is None or im.shape!=(int(v['height']),int(v['width'])):continue
        background=float(np.percentile(im[::17,::17],80))
        return im,background,[pg,str(path.relative_to(d)),oid,*im.shape[::-1],background,
               hashlib.sha256(path.read_bytes()).hexdigest(),v['service']+'/full/full/0/default.jpg']
    raise FileNotFoundError(pg)


def space(im,gray,a,b):
    # Signed horizontal gap of boxes, then the longest consecutive run of
    # paper columns from center to center, at three darkness thresholds.
    x=(a[0]+a[2])//2;u=(b[0]+b[2])//2
    hi=max(a[1],b[1]);lo=min(a[3],b[3])
    if u-x<3 or u-x>175 or lo-hi<8:return None
    h0,h1=max(0,hi-4),min(im.shape[0],lo+4)
    band=im[h0:h1,x:u+1]
    if band.shape[1]!=u-x+1:return None
    report=[b[0]-a[2]]
    # The second-darkest pixel rejects one dark speck in an otherwise blank column.
    values=np.partition(band,1,axis=0)[1]
    for f in FRACTIONS:
        ink=np.flatnonzero(values<gray*f)
        # Discard gaps at the very ends if no stroke was detected to either side.
        if len(ink)<2 or ink[0]>(u-x)*.43 or ink[-1]<(u-x)*.57:return None
        report.append(int(np.diff(ink).max()-1))
    return report


def word_map(f):
    words={};groups=defaultdict(list)
    for i,c,box,tier,*rest in f['glyphs']:groups[i].append((c,box if tier=='T1' else None))
    for j,w in enumerate(f['words']):
        gs=groups[j]
        if gs and ''.join(s for s,_ in gs)==w[3]:words[w[0]]=(w[3],gs)
    return words


def collect():
    original=Counter();seen=Counter();stage=Counter()
    pairs=[];separate=[];manifest=[];observations=[]
    agreed=list(t for t in events('ZL','Q',0,'both') if t.edge=='in')
    for pg,it in groupby(agreed,key=lambda t:t.pg):
        w=word_map(folio(pg))
        items=[]
        for t in it:
            previous=t.name+'.w'+str(t.start)
            original[t.y]+=1
            if t.id not in w or previous not in w:continue
            if w[t.id][0]!=t.current or w[previous][0]!=t.prev:continue
            stage[t.y,'text']+=1
            a=w[previous][1][-1][1];b=w[t.id][1][0][1]
            c=w[t.id][1][1][1] if t.y else None
            if not (a and b and (not t.y or c)):continue
            stage[t.y,'t1']+=1
            items.append((t,a,b,c))
        if not items:continue
        im,gray,row=load_source(pg)
        manifest.append(row)
        for t,a,b,c in items:
            gap=space(im,gray,a,b)
            g2=space(im,gray,b,c) if c else None
            if gap:observations.append((t,gap))
            if not gap or (c and not g2):continue
            seen[t.y]+=1
            part=t.bifolio,pg,t.id,t.prev,t.current,len(t.stem),t.x,t.y
            if c:pairs.append((*part,*gap,*g2))
            if t.x and not c:separate.append((t.bifolio,pg,t.id,'between',t.prev,t.current,*gap))
        # Control contacts y-o in one agreed complete word. No T2 or TA boxes.
        for uid,(word,gs) in w.items():
            name,num=uid.rsplit('.w',1)
            if 'yo' not in word or name not in corpus('ZL') or name not in corpus('IT'):continue
            a,z=corpus('ZL')[name];b,it2=corpus('IT')[name]
            if not a.startswith('P') or not b.startswith('P') or int(num)>len(z):continue
            if z[int(num)-1]!=word or z.count(word)!=1 or it2.count(word)!=1:continue
            for j,((l,x),(r,y)) in enumerate(zip(gs,gs[1:]),1):
                if (l,r)!=('y','o') or not (x and y):continue
                gap=space(im,gray,x,y)
                if gap:separate.append((META[pg]['bifolio'],pg,uid+'+'+str(j),'inside',word,'',*gap))
    table('q_ink.tsv','bifolio page id prev current len prev_y q box1 low1 mid1 high1 box2 low2 mid2 high2',pairs)
    table('q_yo.tsv','bifolio page id relation first second box low mid high',separate)
    table('q_sources.tsv','page path oid width height background sha256 url',manifest)
    table('q_ink_coverage.tsv','q before agree T1 pixel',
       [(y,original[y],stage[y,'text'],stage[y,'t1'],seen[y]) for y in (0,1)])
    return pairs,separate,observations


def measures(rows):
    if not rows:return ('',)*5
    return (len(rows),int(np.min(rows)),float(np.median(rows)),float(np.percentile(rows,90)),int(np.max(rows)))


def analyze(pairs,separate,observations):
    out=[];by=[];yo=[];wide=[];details=[]
    for excluded in ('no77','all','noM'):
        def accept(p):
            return not ((excluded=='no77' and p in ('f77r','f77v')) or (excluded=='noM' and META[p]['quire']=='M'))
        for e in (1,0):
            for minimum in (4,1):
                a=[r for r in pairs if r[5]>=minimum and r[6]==e and accept(r[1])]
                for k,metric in enumerate(NAMES):
                    left=[r[8+k] for r in a];right=[r[12+k] for r in a]
                    score=Counter((x>y)-(x<y) for x,y in zip(left,right))
                    bypage=defaultdict(list)
                    for r in a:bypage[r[0]].append(r[8+k]-r[12+k])
                    s=Counter((median(v)>0)-(median(v)<0) for v in bypage.values())
                    for h,v in sorted(bypage.items()):by.append((excluded,e,minimum,metric,h,*measures(v)))
                    out.append((excluded,e,minimum,metric,*measures(left),*measures(right),
                       score[1],score[0],score[-1],s[1],s[0],s[-1]))
        for relation in ('between','inside'):
            for j,k in enumerate(NAMES):
                g=[r[6+j] for r in separate if r[3]==relation and accept(r[1])]
                yo.append((excluded,relation,k,*measures(g)))
        for j,k in enumerate(NAMES):
            kept=[(t,m[j]) for t,m in observations if len(t.stem)>=4 and accept(t.pg)]
            # Page-specific top quartile before the target, pooled across y and q.
            grouped=defaultdict(list)
            for t,x in kept:grouped[t.pg].append(x)
            thresholds={pg:np.percentile(group,75) for pg,group in grouped.items() if len(group)>=8}
            for cat in ['all','wide','other','ge30']:
                group=[]
                for t,x in kept:
                    if cat=='ge30' and x<30:continue
                    if cat in ('wide','other'):
                        if t.pg not in thresholds or (x>=thresholds[t.pg])!=(cat=='wide'):continue
                    group.append(t)
                comparable=blocks(group,lambda r:(r.pg,r.stem))
                c=Counter((t.x,t.y) for t in group)
                wide.append((excluded,k,cat,len(group),c[1,1],c[1,0]+c[1,1],c[0,1],c[0,0]+c[0,1],*stats(comparable)))
    table('q_contact.tsv','scope prev_y min metric n1 min1 median1 p901 max1 n2 min2 median2 p902 max2 left_longer ties right_longer bif_left bif_tie bif_right',out)
    table('q_contact_each.tsv','scope prev_y min metric bifolio n smallest median p90 largest',by)
    table('q_yo_test.tsv','scope relation metric n min median p90 max',yo)
    table('q_wide.tsv','scope metric part n q_y n_y q_nony n_nony '+COLUMNS,wide)


def check():
    # Known 15 blank columns in a tiny numerical test fixture, and a single speck.
    a=np.full((50,64),220,dtype=np.uint8)
    a[:,10:17]=45;a[:,32:40]=45;a[30,25]=0
    assert space(a,215,[10,20,17,40],[32,20,40,40])==[15]*4
    assert space(a,215,[10,20,17,40],[32,43,40,50]) is None


if __name__=='__main__':
    check()
    analyze(*collect())
