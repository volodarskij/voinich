"""Open alphabet control and predictions for the actual ZL variant readings. Python 3.9+."""
import re,sys
from collections import Counter
from pathlib import Path
from check import BASE, read_ivtff,ZL,IT,save,dataset
from switch.check import P0, EVA, EO

def tokenise(text):
    t=re.sub(r'<![^>]*>|<[%$]>|<@[^>]*>','',text).replace('{','').replace('}','')
    return re.split(r'[.,\s]+|<[-~]>',t)

def all_words(meta, pages):
    result=[]
    for f,lines in pages.items():
        q,_,l,_=meta[f]
        if l not in ('A','B'):continue
        for row in lines:
            for w in row:
                for m in re.finditer(r'[cs]h(?=[a-z])',w):
                    j=m.end()
                    result.append((q,l,(w[j+1:]+'##')[:2],w[j],w[:j]+'X'+w[j+1:]))
    return result

def train(fold, rows):
    bygroup=Counter()
    ctx=Counter()
    for q,l,t,y,mask in rows:
        if q!=fold:
            bygroup[l,y]+=1
            ctx[l,t,y]+=1
    def count(l,t,ch):
        return ctx[l,t,ch]+2*bygroup[l,ch]/sum(bygroup[l,x] for x in 'abcdefghijklmnopqrstuvwxyz')
    return bygroup,ctx,count

def open_test(rows,src):
    all_predictions=[]
    for held in sorted({r[0] for r in rows}):
        g,c,score=train(held,rows)
        alphabet=sorted(set(a for l,a in g))
        seen={r[-1] for r in rows if r[0]!=held}
        by_l={l:max(alphabet,key=lambda x:g[l,x]) for l in 'AB'}
        table={}
        for fold,l,t,a,m in rows:
            if fold!=held:continue
            if (l,t) not in table: table[l,t]=max(alphabet,key=lambda x:score(l,t,x))
            all_predictions.append((m not in seen,by_l[l]==a,table[l,t]==a))
    for subset in ['all','unseen']:
        s=[x for x in all_predictions if subset=='all' or x[0]]
        yield dict(edition=src,subset=subset,n=len(s),AB_hits=sum(x[1] for x in s),AB_tail_hits=sum(x[2] for x in s))

def run():
    meta,zl=read_ivtff(ZL)
    imeta,it=read_ivtff(IT)
    rows=all_words(meta,zl)
    save('open.tsv',[*open_test(rows,'ZL'),*open_test(all_words(imeta,it),'IT')])
    other={m[1]+'.'+m[2]:tokenise(m[3]) for r in IT.read_text(encoding='utf8').splitlines() if (m:=P0.match(r))}
    variants=[]
    binary,_=dataset(ZL)
    for raw in ZL.read_text(encoding='utf8').splitlines():
        m=P0.match(raw)
        if not m:continue
        key=m[1]+'.'+m[2]
        fold,_,l,_=meta[m[1]]
        if l not in ('A','B'):continue
        for token in tokenise(m[3]):
            v=re.fullmatch(r'([a-z]*[cs]h)\[([a-z]):([a-z])\]([a-z]*)',token)
            if not v:continue
            left,x,y,right=v.groups()
            forms=[left+a+right for a in (x,y)]
            if not all(EVA.fullmatch(f) for f in forms):continue
            tail=(right+'##')[:2]
            group,c,score=train(fold,rows)
            scores=[score(l,tail,a) for a in (x,y)]
            if {x,y}==set('eo') and len(EO.findall(forms[0]))==1:
                pool=[a for q,r,t,f,a in binary if q!=fold and r==l]
                votes=[a for q,r,t,f,a in binary if q!=fold and r==l and f==tail]
                prob=(sum(votes)+2*sum(pool)/len(pool))/(len(votes)+2)
                scores=[prob if a=='e' else 1-prob for a in (x,y)]
                support=f'e={sum(votes)} o={len(votes)-sum(votes)}'
                mode='eo'
            else:
                support=f'{x}={c[l,tail,x]} {y}={c[l,tail,y]}'
                mode='two_options'
            if sum(scores)==0:continue
            pred=forms[int(scores[1]>scores[0])]
            hits=[w for w in forms if w in other.get(key,[])]
            variants.append(dict(locus=key,mode=mode,group=l,masked=token,training=support,
                                 choice=pred,weight=round(max(scores)/sum(scores),4),
                                 IT_same_line=hits[0] if len(hits)==1 else '-',first_ZL=forms[0]))
    save('variants.tsv',variants)
    for mode in ('eo','two_options'):
        sub=[r for r in variants if r['IT_same_line']!='-' and r['mode']==mode]
        print(mode,len(sub),'model',sum(r['choice']==r['IT_same_line'] for r in sub),'first',sum(r['first_ZL']==r['IT_same_line'] for r in sub))
if __name__=='__main__':run()
