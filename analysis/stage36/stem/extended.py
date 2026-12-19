"""Exploratory sensitivity to missing pch/psh initials and to the common po onset."""
import measure as m
from source import B,read,fol,fetch,url,write
from collections import defaultdict, Counter
from PIL import Image
import numpy as np
import sys
D=m.D

def more(p):
    f=fol(p)
    g=defaultdict(list)
    for it in f['glyphs']:g[it[0]].append(it)
    rows={r.name:r for r in m.corpus if r.p==p and r.kind=='P0'}
    for i,w in enumerate(f['words']):
        name,idx=w[0].rsplit('.w',1)
        if name not in rows:continue
        row=rows[name]
        k=int(idx)-1
        if not(0<=k<len(row.words) and row.words[k] and w[3]==row.words[k]==''.join(t[1] for t in g[i])):continue
        if f['lines'][w[1]][0]!=name:continue
        bl=f['lines'][w[1]][4]
        h=bl[4] if bl else None
        for j,t in enumerate(g[i]):
            if not j:continue
            left=g[i][j-1]
            if left[1]!='p' or not(left[2] and t[2] and h):continue
            kind='innerP' if j>=2 else 'leadP' if not k and row.start else 'otherP'
            if w[0] in m.PILOTS and j==1:kind='pilot'
            if kind not in ('leadP','innerP'):continue
            good=m.legal(t) and m.legal(left)
            if t[1]=='o' and good:cohort='po'
            elif t[1] in ('ch','sh') and not good and kind=='leadP':cohort='missing'
            else:continue
            x,top,end,y=t[2]
            yield dict(page=p,id=w[0],ZL=w[3],IT=w[4] or '',paragraph=int(row.start),kind=kind,
                       position=j+1,prev=left[1],glyph=t[1],prev_tier=left[3],tier=t[3],
                       h=h,x=x,y=y,prev_left=left[2][0],prev_top=left[2][1],prev_bottom=left[2][-1],
                       prev_height=round((left[2][-1]-left[2][1])/h,3),cohort=cohort)
if __name__=='__main__' and '--view' in sys.argv:
    pairs=[]
    for p in m.pages:
        f=fol(p)
        for t in more(p):
            x=max(0,min(t['prev_left']-45,t['x']-115)); y=max(0,t['prev_top']-30)
            w=min(t['x']+155,f['width'])-x; h=min(t['y']+50,f['height'])-y
            pairs.append(('stem/examples/'+t['id']+'-'+str(t['position']),url(p,f'{x},{y},{w},{h}')))
    fetch(pairs,'stem/extended_links.tsv')
    sys.exit(0)
if __name__=='__main__':
    rows=[]
    for page in m.pages:
        block=list(more(page))
        if not block:continue
        f=fol(page)
        img=Image.open(D/'yale'/f'{page}.jpg')
        assert img.size==(f['width'],f['height'])
        arr=np.asarray(img).mean(axis=2,dtype=np.float32)
        for t in block:
            t['gap'],t['from_x'],t['to_x']=m.gap(arr,t)
            t['gap45']=m.gap(arr,t,45)[0]
            t['gap75']=m.gap(arr,t,75)[0]
            rows.append(t)
    write(D/'extended.tsv',rows)
