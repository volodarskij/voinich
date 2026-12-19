from lex import *
pages={r.p for r in read('ZL') if r.kind=='P0'}
rows=[]
for p in sorted(pages):
    f=fol(p)
    for a,b in zip(f['glyphs'],f['glyphs'][1:]):
        if a[0]!=b[0] or a[1] not in ('a','e','o') or b[1] not in ('m','k','t','r','g','l','n') or not a[2] or not b[2]:continue
        w=f['words'][b[0]];line=f['lines'][w[1]]
        if line[1]!='P' or w[3]!=w[4] or a[3]!='T1' or b[3]!='T1':continue
        x,y,u,v=a[2];h=v-y
        if h<10:continue
        rows.append(dict(p=p,id=w[0],word=w[3],a=a[1],b=b[1],shift=round((b[2][1]+b[2][3]-y-v)/(2*h),4)))
write(D/'height.tsv',rows)
for a in ('o','a','e'):
    for b in 'kmtrlgn':
        d=[r['shift'] for r in rows if r['a']==a and r['b']==b]
        if d:print(a,b,len(d),np.round(np.quantile(d,[.1,.5,.9]),3),round(np.mean(np.array(d)>0),3))
