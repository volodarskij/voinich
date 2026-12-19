"""Look for paired layouts holding either entire flanking word fixed, and then both."""
from test import *
def main(book,join):
 rows=[r for r in read(book,join) if r.kind=='P0']
 cases=[];rev=defaultdict(list)
 for r in rows:
  for i,w in enumerate(r.words):
   if not w or i<1:continue
   first=r.cuts[i-1]
   if first not in ('.','<->'):continue
   before=r.words[i-1]
   after=r.words[i+1] if i+1<len(r.words) and r.cuts[i]=='.' else ''
   if first=='.':rev[w].append((r,i,before,after))
   elif re.fullmatch('[oysd][kt].*',w):cases.append((r,i,w,before,after))
 print(book,'join',join,'cases',len(cases),'both flanks',sum(bool(a and b) for r,i,w,a,b in cases))
 with (D/(book+'_reflow_'+str(int(join))+'.tsv')).open('w') as f:
  print('mode','gap','i','preceding','form','next','other','j','preceding2','form2','next2','left','right','other_hand',sep='\t',file=f)
  for change in ['minus','exact']:
   counts=Counter()
   for r,i,w,a,b in cases:
    hit=set()
    for s,j,c,d in rev[w[1:] if change=='minus' else w]:
     if sheet(r.p)==sheet(s.p):continue
     hit.add('any')
     left=(a==c and bool(a));right=(b==d and bool(b))
     if left:hit.add('left')
     if right:hit.add('right')
     if left and right:hit.add('both')
     if not left and not right:continue
     if r.hand!=s.hand:
      hit.add('different_hand')
      if left and right:hit.add('different_hand_both')
     print(change,r.name,i+1,a,w,b,s.name,j+1,c,s.words[j],d,int(left),int(right),int(r.hand!=s.hand),sep='\t',file=f)
    counts.update(sorted(hit))
   print(change,sorted(counts.items()))
if __name__=='__main__':
 for b in FILES:
  main(b,True)
 main('ZL',False)
