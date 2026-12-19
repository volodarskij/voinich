from theme import *
U=B/'numbers'
# Manual extraction of explicit numbers in the two frozen sets of notes.
c={2:[24,31,36,44,60,65,79,80,91,96],
   3:[3,5,7,16,39,54,64,67,68,70,72,75,83,93,94,105],
   4:[18,50,84],5:[8,9,29,51],6:[102]}
single={9,51,70,72,83,84}
def grab():
 fixed={f'I{i:03}':k for k,v in c.items()for i in v}
 out=[]
 for r in items:
  a,b=[t[r['id']]for t in labelsets];i=r['id'];d=a['heads']
  if i in fixed:assert d==b['heads']=='2'
  if d!=b['heads']or d=='?':continue
  if d=='2' and i not in fixed:continue
  out.append(dict(id=i,count=int(d)if d!='2'else fixed[i],weak=int(int(i[1:])in single),first=a['note'],second=b['note']))
 write(U/'exact.tsv',out)
 print(len(out),Counter(r['count']for r in out))
if __name__=='__main__':grab()
