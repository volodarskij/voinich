from sim import *
# A letter-based approximation to a restricted inventory, all syllables CV.
def restrict(w):
 vowels='aeiouy'
 group=['bp','td','kgcq','fv','szx','jhrl','mn','w']
 out=[];pending=0
 for c in w:
  if c in vowels:
   out.extend([pending or 9,10+vowels.index(c)%5]);pending=0
  else:pending=next(i+1 for i,s in enumerate(group) if c in s)
 if pending:out.extend([pending,11])
 return bytes(out)
def job(i):
 seq=texts[i%3 if i<60 else 3];mid=len(seq)//2
 start=random.Random(9317+i).randrange(0 if i<60 else mid,(mid if i<60 else len(seq))-N+1)
 return ['CV',i,*evaluate(inject(map(restrict,seq[start:start+N])))]
if __name__=='__main__':
 from multiprocessing import Pool
 with Pool(4) as p:rows=p.map(job,range(90))
 save('cv','model run '+' '.join(fields),rows)
 print(np.mean([r[2:] for r in rows],0))
