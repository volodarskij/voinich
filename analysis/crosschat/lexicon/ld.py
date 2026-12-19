from lex import *
from PIL import Image
lines={r.name:r for r in read('ZL') if r.kind in ['P0','P1']}
out=[]
for p in sorted({r.p for r in lines.values()}):
    f=fol(p);path=D.parents[1]/'stage38/cache'/(p+'.jpg')
    if not f or not path.exists():continue
    targets=[]
    for a,b in zip(f['glyphs'],f['glyphs'][1:]):
        if not a[2] or not b[2] or a[1]!='l' or b[1]!='d':continue
        u,w=[f['words'][t[0]]for t in (a,b)]
        line=w[0].split('.w')[0]
        if u[1]!=w[1] or line not in lines:continue
        r=lines[line];i=int(w[0].split('.w')[1])-1
        if not 0<=i<len(r.words) or w[3]!=r.words[i] or w[3]!=w[4] or u[3]!=u[4]:continue
        if a[0]==b[0]:cut='internal'
        elif i and u[3]==r.words[i-1] and r.cuts[i-1] in ('.',','):cut=r.cuts[i-1]
        else:continue
        targets.append((a,b,dict(line=line,ill=r.ill,cut=cut,first=u[3],second=w[3],last=int(i==len(r.words)-1))))
    if not targets:continue
    im=np.asarray(Image.open(path).convert('L'))
    if im.shape!=(f['height'],f['width']):continue
    for a,b,t in targets:
        x=(a[2][2]+b[2][0])//2;y=max(a[2][3],b[2][3])-20
        t['box']=b[2][0]-a[2][2]
        for th in [120,140]:
            blank=(im[y-24:y+20,x-55:x+55]<th).sum(0)<=1
            t['w'+str(th)]=max([0]+[len(m[0]) for m in re.finditer('1+', ''.join(map(str,blank.astype(int))))if m.start()<=60 and m.end()>=50])
        out.append(t)
write(D/'ld.tsv',out)
for section in ['all','B']:
    for cut in ['internal','.',',']:
        for last in [0,1]:
            v=[[r[k]for k in ('box','w120','w140')]for r in out if r['cut']==cut and r['last']==last and section in ('all',r['ill'])]
            if v:print(section,cut,last,len(v),np.median(v,axis=0))
