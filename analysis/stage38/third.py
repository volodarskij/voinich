from variants import *
def main():
 out=[]
 for label,book,join in [('ZL','ZL',False),('join','ZL',True),('IT','IT',False)]:
  m=defaultdict(set)
  for t in read(book,join):
   if t.kind.startswith('P'):m[t.p].update(x for x in t.words if x)
  all_={}
  for sh in ('Q1','Q2'):
   target=[r for r in load(T/'reveal.tsv')if r['book']==label and r['sheet']==sh and r['f']=='heads']
   obs=tuple(int(r['obs'])for r in target)
   vals=[len({'dain','dal'}&m[t['p']])-int('dam'in m[t['p']])for t in target]
   def score(y):
    return mean(vote((y[i]-y[j])*(vals[i]-vals[j]))for i,j in combinations(range(len(obs)),2)if y[i]!=y[j])
   all_[sh]=[score(obs),np.array([score(y)for y in sorted(set(permutations(obs)))])]
  z=all_['Q1'][0];v=all_['Q2'][0];p=(all_['Q1'][1][:,None]+all_['Q2'][1]).ravel()
  out.append(dict(book=label,Q1=z,Q2=v,average=(z+v)/2,upper=int(np.sum(p>=v+z-1.e-10)),total=len(p)))
 write(T/'third.tsv',out)
if __name__=='__main__':main()
