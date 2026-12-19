from feet import *
from match import *
def joined():
    rows=[]
    for tag in ['pilot','T','extra']:
        s=read('geometry/feet_'+tag+'.tsv')
        for r in s:
            j=int(r['order']);n=int(r['n'])
            r.update(tag=tag,zone=int((j-.5)*3/n),side= 'first' if j==1 else 'second'if j==2 else 'last' if j==n else 'penultimate' if j==n-1 else 'other')
            for g in ['foot','margin','after','centres','offset_next','width']:
                r[g+'_h']=round(float(r[g])/float(r['h']),5) if r[g] else ''
            rows.append(r)
    return rows
def result(rows):
    out=[]
    S=[r for r in rows if r['tag']!='pilot']
    main=[r for r in S if r['mode']=='main']
    def describe(rows,kind,measures,cond=[],verbose=False,unit='sheet'):
        for metric in measures.split():
            target=kind=='pooled' and metric in ['foot','margin']
            draws=20000 if target else 3000
            perm=99999 if target else 9999
            res=compare(rows,lambda r:float(r[metric])if r[metric]!=''else None,['p','key']+cond,draws=draws,perm=perm,cluster=unit)
            if not res:continue
            if verbose:print(kind,metric,*[res[k]for k in ['n','pairs','clusters','diff','lo','hi','acc','pplus','won','lost']])
            out.append(dict(set=kind,metric=metric,condition=' '.join(cond),unit=unit,**res))
    describe(main,'pooled','foot margin',verbose=True)
    describe(main,'by_quire','foot margin',unit='q',verbose=True)
    for tag in ['T','extra','pilot']:
        rr=[r for r in rows if r['mode']=='main'and r['tag']==tag]
        describe(rr,tag,'foot margin after offset_next width centres',verbose=True)
    V='foot margin after width offset_next tosecond centres midtilt bottom1 bottom2 skew xerror area1 area2 shift1 shift2 depth gap strength1 strength2 h nxtwidth off3 leftOver wordwidth gapPrev gapAfter frac foot_h margin_h'
    describe(main,'detail',V,verbose=False)
    for mode in ['low','left','right','behind','ahead','thick']:
        rr=[r for r in S if r['mode']==mode]
        describe(rr,mode,'foot margin after xerror centres')
    for f in ['q','hand','lang','sect','side','nxt']:
        for k,count in Counter(r[f]for r in main).most_common():
            if count>=35:describe([r for r in main if r[f]==k],f+'_'+k,'foot margin after width offset_next centres')
    for cond in [['side'],['zone'],['line']]:
        describe(main,'same_'+'_'.join(cond),'foot margin centres offset_next',cond)
    describe([r for r in main if r['margin']!=''],'third','foot margin after')
    describe([r for r in main if r['restT']=='1'],'allT1','foot margin after off3 offset_next')
    describe([r for r in main if r['side']=='other'],'middle','foot margin after')
    describe([r for r in main if r['nxt'] in ('e','o','a')],'simple','foot margin after')
    describe([r for r in main if min(float(r['strength1']),float(r['strength2']))>.40 and float(r['gap'])<.30],'strong','foot margin centres')
    describe([r for r in main if r['margin']and r['offset_next']and abs(float(r['margin'])-float(r['tosecond']))<.35*float(r['h'])],'pitch','foot margin after nxtwidth off3')
    tsv('geometry/results.tsv',out)

if __name__=='__main__':result(joined())
