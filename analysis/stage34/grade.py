from source import *
T=B/'end'
def grade():
 rows=load(T/'key.tsv')
 rec=[]
 for reader in ['one','two']:
  votes={r['id']:r for r in load(T/(reader+'.tsv'))}
  assert len(votes)==len(rows)
  base={r['id']:r['a'] for r in rows if r['a']==r['b']!='?'}
  print(reader,len(base),sum(votes[i]['pick']==s for i,s in base.items()),Counter((s,votes[i]['pick']) for i,s in base.items()))
  for r in rows:
    i=r['id'];d=votes[i];z=d['pick']
    tp=sum(s==z==votes[j]['pick'] for j,s in base.items());n=sum(s==z for j,s in base.items());got=sum(votes[j]['pick']==z for j in base)
    rec.append(dict(reader=reader,id=i,loc=r['loc'],a=r['a'],b=r['b'],pick=z,conf=d['conf'],tp=tp,class_size=n,predicted=got))
    if i not in base:print(rec[-1])
 write(T/'checks.tsv',rec)
if __name__=='__main__':grade()
