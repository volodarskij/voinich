import sim
from sim import *
from multiprocessing import Pool
def job(t):
 mode,i=t
 if mode=='reduced':
  # Merge selected letter pairs; deliberately lossy proxy
  table=bytes.maketrans(bytes(range(256)),bytes([j if j==0 else (j if j<=14 else 1+(j-15)%14) for j in range(256)]))
  seq=[x.translate(table) for x in generate('letters',i%3 if i<60 else 3,9317+i,i>=60)]
 else:seq=generate(mode,i%3,9317+i,i>=60)
 return [mode,i,*evaluate(inject(seq))]
if __name__=='__main__':
 with Pool(5) as pool:rows=pool.map(job,[(mode,i) for mode in ['copy05','copy10','copy15','reduced'] for i in range(90)])
 save('extra','model run '+' '.join(fields),rows)
