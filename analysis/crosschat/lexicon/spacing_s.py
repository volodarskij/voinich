from lex import *
from PIL import Image
from scipy.stats import mannwhitneyu
rows={r.name:r for r in read('ZL') if r.kind=='P0'}
out=[]
for p in sorted({r.p for r in rows.values()}):
    f=fol(p);path=D.parents[1]/'stage38/cache'/(p+'.jpg')
    if not f or not path.exists():continue
    targets=[]
    for i,g in enumerate(f['glyphs']):
        if i==0 or i+1==len(f['glyphs']) or not g[2]:continue
        w=f['words'][g[0]];name=w[0].split('.w')[0]
        if name not in rows or not w[3] or not (g[1]=='s' or len(w[3])==1):continue
        a,b=f['glyphs'][i-1],f['glyphs'][i+1]
        if not a[2] or not b[2] or any(f['words'][h[0]][1]!=w[1] for h in (a,b)):continue
        if max(g[2][0]-a[2][2],b[2][0]-g[2][2])>100:continue
        if w[3]==g[1]:
            j=int(w[0].split('.w')[1])-1;r=rows[name]
            if not 0<j<len(r.words)-1 or r.words[j]!=w[3] or r.cuts[j-1] not in '.,' or r.cuts[j] not in '.,':continue
            kind='solo' if g[1]=='s' else 'other'
            cuts=''.join(r.cuts[j-1:j+1])
        elif w[3]==w[4] and g[1]=='s':
            kind='inside';cuts=''.join('i' if g[0]==h[0]else '.' for h in (a,b))
        else:continue
        targets.append((w,g,a,b,kind,cuts))
    if not targets:continue
    im=np.asarray(Image.open(path).convert('L'))
    if im.shape!=(f['height'],f['width']):continue
    def width(g,h,t):
        x=(g[2][2]+h[2][0])//2;y=max(g[2][3],h[2][3])-20
        blank=(im[y-24:y+20,x-55:x+55]<t).sum(0)<=1
        return max([0]+[len(m[0])for m in re.finditer('1+',''.join(map(str,blank.astype(int))))if m.start()<=60 and m.end()>=50])
    for w,g,a,b,kind,cuts in targets:
        row=dict(page=p,id=w[0],word=w[3],agree=int(w[3]==w[4]),kind=kind,cuts=cuts)
        for t in (120,140):
            row['L'+str(t)]=width(a,g,t);row['R'+str(t)]=width(g,b,t)
        out.append(row)
write(D/'spacing_s.tsv',out)
for t in ('120','140'):
    print(t)
    for side,i in [('L',0),('R',1)]:
        u,v=[[r[side+t] for r in out if r['kind']=='inside' and r['cuts'][i]==c] for c in 'i.']
        print(side,'internal/space',len(u),len(v),np.median(u),np.median(v),round(mannwhitneyu(v,u).statistic/len(u)/len(v),3))
    for k,c,eq in [('solo','..',1),('other','..',1),('solo','..',0),('solo',',.',None),('solo','.,',None)]:
        a=[(r['L'+t],r['R'+t])for r in out if r['kind']==k and r['cuts']==c and eq in [None,r['agree']]]
        if not a:continue
        l,h=np.array(a).T
        print(k,c,eq,len(a),np.median(l),np.median(h),sum(l<h),sum(l>h))
