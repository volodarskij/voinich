"""Generate and shuffle both types of hidden-key cases and two lookalikes."""
from transfer import *
import random,gzip
from dataclasses import replace
def run():
    rng=random.Random(41610419)
    src=list(events('ZL'))
    leftpred={}
    for q in sorted(set(z.quire for z in src)):
        pred=train([replace(v,right='') for v in src if v.quire!=q],'p')
        for z in src:
            if z.quire==q and z.where=='top_inner' and z.tag in ('p','f'):
                leftpred[z]=pred(replace(z,right=''))
    tasks=[]
    for typ in ('bare','expanded','permuted','left'):
        symbols={'bare':('k','t'),'expanded':('ke','te')}.get(typ,('p','f'))
        by=defaultdict(lambda:defaultdict(list))
        for z in src:
            if z.quire not in PILOT and z.where=='top_inner' and z.tag in symbols:by[z.quire][z.page].append(z)
        for rep in range(96):
            enc=typ in ('bare','expanded')
            key=rng.randint(0,1)
            public=[];n=0
            for q,v in sorted(by.items()):
                pages=list(v)
                for page in rng.choices(pages,k=len(pages)):
                    n+=1
                    examples=v[page][:]
                    rng.shuffle(examples)
                    tags=[z.tag for z in examples]
                    if typ=='permuted':rng.shuffle(tags)
                    elif typ=='left':tags=['p' if rng.random()<leftpred[z] else 'f' for z in examples]
                    else:tags=['p' if z.tag==symbols[key] else 'f' for z in examples]
                    for z,t in zip(examples,tags):
                        public.append((q,n,z.left,z.right,t))
            tasks.append((typ,'k' if enc and key==0 else 't' if enc else '',int(typ=='expanded') if enc else '',public))
    rng.shuffle(tasks)
    rows=[];private=[]
    for i,(tag,target,exp,items) in enumerate(tasks):
        task='u%03d'%(i+1)
        private.append([task,tag,target,exp,len(items)])
        for item in items:rows.append('\t'.join(map(str,(task,*item)))+'\n')
    (T/'question.tsv.gz').write_bytes(gzip.compress(('task\tquire\tpanel\tleft\tright\tobserved\n'+''.join(rows)).encode(),mtime=0))
    tbl('key','task source p_means e inserted',private)
    print(len(tasks),len(rows))
if __name__=='__main__':run()
