"""External genres, only the training paragraphs enter the predictor."""
from transfer import *
from dataclasses import replace
def mark(t):
    return {'L':'labels','R':'radii','C':'circles'}.get(t[0],'other')
def other(ed):
    for l in corpus(ed):
        para=l.kind in ('P0','P1')
        if l.page=='f57v':continue
        for j,w in enumerate(l.words):
            if '?' in w:continue
            u=units(w,True)
            for m in re.finditer('[PFKT]' if para else '[pfkt]',u):
                c=m[0]
                keep=u[m.end():m.end()+1] in list('CSaoy')
                z=Event(l.id,l.page,l.quire,l.sheet,l.hand,j+1,m.start()+1,w,l.kind,l.first,c.lower(),neutral(u[:m.start()]),neutral(u[m.end():]),False)
                subtype='bench' if para else mark(l.kind)
                yield z,subtype,keep
def crop(z,side):
    return replace(z,right='') if side=='left' else replace(z,left='') if side=='right' else z
def forecasts(ed):
    src=list(events(ed));tg=list(other(ed))
    for q in sorted(set(z.quire for z,cat,b in tg)):
        trains=[v for v in src if v.quire!=q]
        funcs={(name,side):train([crop(v,side) for v in trains],name) for name,side in [('k','left'),('k','right'),('k','both'),('p','left')]}
        for z,cat,b in tg:
            if z.quire!=q:continue
            pred={name+'_'+side:(1 if name=='p' else -1)*(f(crop(z,side))-.5) for (name,side),f in funcs.items()}
            pred['o']=int(z.left=='o')
            yield replace(z,page=z.page+'.'+cat),cat,b,pred
def rand(rows):
    if not rows:return ('','')
    rng=np.random.default_rng(550714)
    pp=(sum(n1*n0 for _,n1,n0,_,_ in rows))
    scores=np.zeros(20000)
    for z,n1,n0,x,y in rows:
        take=np.argsort(rng.random((19999,n1+n0)),axis=1)[:,:n1]
        scores[1:]+=np.sum(x[take,0],axis=1)-n1*(n1-1)/2
        scores[0]+=y[0]
    return np.mean(scores>=scores[0]),np.quantile(scores[1:]/pp,.99)
def main():
    out=[];summary=[];by=[]
    for ed in FILES:
        tg=list(forecasts(ed));mods=list(tg[0][3])
        out.extend([ed,z.id,z.pos,z.offset,z.word,z.quire,cat,int(b),z.where,z.tag,z.left,z.right,*p.values()] for z,cat,b,p in tg)
        for group in ('main','labels','radii','circles','other','unfiltered','bench'):
            x=[]
            for z,c,b,p in tg:
                if group in ('main','unfiltered'):
                    if c=='bench' or not b and group=='main':continue
                elif c!=group or not b and c!='bench':continue
                x.append((z,p))
            for lab,opts in [('p',(['p'],['f'])),('t',(['t'],['k']))]:
                rows=list(trials(x,opts,mods))
                quires=sorted(set(z.quire for z,p in x))
                for i,m in enumerate(mods):
                    rr=list(totals(rows,quires,i))
                    prob=rand(rows) if i==0 else ('','')
                    cnt=[sum(z.tag in which for z,p in x) for which in opts]
                    summary.append([ed,group,lab,m,*cnt,*rr,*prob])
                    if group=='main' or i==0 and group=='bench':
                        if m in ('k_left','k_right','p_left'):
                            print(ed,group,lab,m,cnt,rr[:4],round(rr[4],4) if rr[4]!='' else '-',prob[0])
                for z,n1,n0,arr,v in rows:
                    by.append([ed,group,lab,z.page,z.quire,n1,n0,n1*n0,*v])
    tbl('other_scores','edition locus position offset EVA quire genre filter kind tag left right '+' '.join(mods),out)
    tbl('other_transfer','edition selection hidden by ones zeros quires pages pairs wins fraction low005 high995 equal_pages noT sign_greater sign_less p_test cutoff99',summary)
    tbl('other_by','edition selection hidden unit quire ones zeros pairs '+' '.join(mods),by)
if __name__=='__main__':main()
