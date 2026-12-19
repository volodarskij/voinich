from lex import *
from scipy.optimize import minimize
from scipy.special import expit
from scipy.sparse import csr_matrix
def build(ed):
 rows=[]
 for r in read(ed):
  if r.kind!='P0':continue
  for i,w in enumerate(r.words[1:-1],1):
   a,b=r.words[i-1],r.words[i+1];m=re.findall('[cs]h',w)
   if len(m)!=1 or not a or not b or r.cuts[i-1:i+1]!=['.','.']:continue
   stem=re.sub('[cs]h','_',w)
   rows.append(dict(q=r.q,p=r.p,line=r.name,i=i,stem=stem,sh=int(m[0]=='sh'),b=b,qo=int(b.startswith('qo')),fam=int(b.startswith(('o','qo'))),lang=r.lang,hand=r.hand,sec=r.ill,pre=a[-2:],pos=3*i//len(r.words),start=int(r.start),end=int(r.end),last=int(i==len(r.words)-2)))
 return rows
def model(d,task):
 rng=np.random.default_rng(42);q=np.array([r['q'] for r in d]);p=np.array([r['p'] for r in d])
 sh=np.array([r['sh'] for r in d]);control=sh.copy()
 for pg in sorted(set(p)):control[p==pg]=rng.permutation(sh[p==pg])
 y=np.array([r['fam' if task=='fam' else 'qo'] for r in d])
 keys={};rr=[];cc=[]
 for i,r in enumerate(d):
  f=[str(k)+'='+str(r[k]) for k in ['stem','lang','hand','sec','pre','pos','start','end','last']]
  s=r['stem'];f+=['bias','tail'+s[-2:],'init'+str(s.startswith('_')),'pre1'+r['pre'][-1]]
  if task=='visible':
   b=r['b'].removeprefix('q')
   f+=['b'+b,'h'+b[:2],'g'+b[:3],'len'+str(len(b))]
  for k in f:rr.append(i);cc.append(keys.setdefault(k,len(keys)))
 X=csr_matrix((np.ones(len(rr)),(rr,cc)),shape=(len(d),len(keys)))
 from scipy.sparse import hstack
 losses=[];pred=[]
 for x in [None,sh,control]:
  A=X if x is None else hstack([X,x[:,None]]).tocsr()
  z=np.zeros(len(d))
  for k in sorted(set(q)):
   sel=q==k;B=A[~sel];v=y[~sel]
   def obj(b):
    h=B@b
    return (np.logaddexp(0,h)-h*v).sum()+2*b@b,B.T@(expit(h)-v)+4*b
   fit=minimize(obj,np.zeros(A.shape[1]),method='L-BFGS-B',jac=True)
   assert fit.success
   z[sel]=A[sel]@fit.x
  losses.append((np.logaddexp(0,z)-y*z)/np.log(2));pred.append(expit(z))
 for part in [True,False]:
  sel=np.isin(q,['M','T'])==part
  if not sel.any():continue
  gain=losses[0]-losses[1]
  print(task,part,sum(sel),sum(y[sel]),np.mean(np.array(losses)[:,sel],1).round(5),np.sum((np.array(pred)[:2,sel]>=.5)==y[sel],1),round(gain[sel].sum(),2),sum(gain[q==k].sum()>0 for k in set(q[sel])),len(set(q[sel])))
 for i,r in enumerate(d):
  for j,label in enumerate(['base','sh','perm']):r[task+'_'+label]=round(pred[j][i],7)
if __name__=='__main__':
 for ed in ['ZL','IT']:
  d=build(ed);print(ed)
  for t in ['qo','fam','hidden','visible']:model(d if t in ('qo','fam') else [r for r in d if r['fam']],t)
  write(D/(ed+'_reverse_qo.tsv'),[{**{k:'' for k in ['hidden_base','hidden_sh','hidden_perm','visible_base','visible_sh','visible_perm']},**r} for r in d])
