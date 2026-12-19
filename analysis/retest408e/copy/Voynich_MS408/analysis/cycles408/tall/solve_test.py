"""Accept anonymized questions only, plus the reference grammar from body lines."""
from transfer import *
from dataclasses import replace
import gzip,csv
def models():
    ref=[v for v in events('ZL') if v.where=='body_inner' and v.tag in ('k','t','ke','te')]
    with gzip.open(T/'question.tsv.gz','rt') as fp:
        qs=sorted(set(r['quire'] for r in csv.DictReader(fp,delimiter='\t')))
    scores={};cal={}
    for q in qs:
        train0=[v for v in ref if v.quire!=q];ke=train(train0,'e')
        k=train([replace(v,right='') for v in train0],'k')
        yes=np.mean([ke(v) for v in train0 if v.tag in ('ke','te')])
        no=np.mean([ke(v) for v in train0 if v.tag in ('k','t')])
        assert yes>no
        scores[q]=(k,ke);cal[q]=[no,yes]
    return scores,cal
def run():
    predictors,anchors=models()
    @lru_cache(None)
    def predict(q,a,b):
        scor,sc_e=predictors[q];no,yes=anchors[q]
        z=Event('','',q,'','',2,1,'','',False,'',a,b,False)
        return scor(replace(z,right='')),(sc_e(z)-no)/(yes-no)
    answer=[]
    with gzip.open(T/'question.tsv.gz','rt') as f:
        for ident,seq in groupby(csv.DictReader(f,delimiter='\t'),lambda r:r['task']):
            total=0;wins=0;es=[]
            for _,group in groupby(seq,lambda r:r['panel']):
                p=[];other=[]
                for r in group:
                    s,e=predict(r['quire'],r['left'],r['right'])
                    (p if r['observed']=='p' else other).append(s)
                    es.append(e)
                if not p or not other:continue
                total+=len(p)*len(other)
                wins+=sum(1 if u-v>1e-12 else .5 if abs(u-v)<=1e-12 else 0 for u in p for v in other)
            a=wins/total if total else .5
            best='k' if a>.5 else 't' if a<.5 else '?'
            b=float(np.mean(es))
            answer.append([ident,len(es),total,wins,a,b,best,int(b>.5),int(total>=25 and max(a,1-a)>.55)])
    tbl('answers','task items pairs wins rate e_average guessed_p guessed_e report',answer)
    print(len(answer),'completed')
if __name__=='__main__':run()
