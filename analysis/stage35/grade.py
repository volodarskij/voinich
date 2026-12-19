from make import *
def decode():
 raw=load(K/'reader/guesses.tsv')
 sets=lambda arr:{k:list(g) for k,g in groupby(arr,key=lambda r:r['batch'])}
 test=sets(load(K/'packet/test.tsv'));train=sets(load(K/'packet/train.tsv'))
 result=[]
 for r,d in zip(load(K/'key.tsv'),raw,strict=True):
  name=r['batch'];assert name==d['batch']
  real=r['mode']=='real'
  opt=[r[k]for k in 'ABCD']
  def samples(t):
   return [Token(t,t,t,(),x['form'],'',0,x['left'],x['right'])for x in (train if t=='a' else test)[name]]
  model=Fit(samples('a'),'LR','group')
  scores=np.mean([model.score(x,opt)for x in samples('b')],axis=0)
  best=opt[np.argmax(scores)]
  def tr(t):
   return ('die der den dem' if r['origin']=='german' else 'iin in r l').split()[opt.index(t)] if t in opt else t
  result.append(dict(batch=name,source=r['origin'],mode=r['mode'],hidden=r['hidden'],unique_templates=int(r['unique']) if r['mode']!='random' else '',decision=tr(d['guess']),best=tr(d['best']),confidence=d['confidence'],right=tr(d['right_best']),both=tr(best),correct='' if real else int(d['guess']==r['answer']),offered=int(d['guess']!='-'),forced='' if real or r['mode']=='random' else int(d['best']==r['style']),alt='' if real or r['mode']=='random' else int(best==r['style'])))
 write(K/'graded.tsv',result)
 summary=[]
 for source in ['german','base','all']:
  for mode in ['plain','random','style','real']:
   rows=[r for r in result if r['source']==source and r['mode']==mode]
   if not rows:continue
   summary.append(dict(source=source,mode=mode,n=len(rows),min_templates=min(r['unique_templates']for r in rows),**{k:sum(r[k]for r in rows) if rows[0][k]!="" else "" for k in ('offered','correct','forced','alt')}))
 write(K/'total.tsv',summary)
if __name__=='__main__':decode()
