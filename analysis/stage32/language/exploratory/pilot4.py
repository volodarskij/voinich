exec(open('pilot2.py').read().split('for k in range(-3,5)')[0])
def check(k, fn):
 L=[]
 for r in rs:
  for j,w in enumerate(r.words):
   if not w:continue
   if j==len(r.words)-1 or k<0 and (j==0 or j-k>=len(r.words)): continue
   i=j-k
   if i<0:continue
   if k>=0 and '<->' in r.cuts[i:j+1]: continue
   if k<0 and '<->' in r.cuts[j-1:i-1]:continue
   if k<0 and r.cuts[i-1]=='<->': label='cut'
   elif k<0 and i==len(r.words)-1: label='drop'
   elif k>=0 and i==0: label='drop' if r.start else 'line'
   elif k>=0 and r.cuts[i-1]=='<->':label='cut'
   else:label='mid'
   if label=='drop':continue
   L.append((r.p,r.q,r.lang,label,len(r.words)-j-1,fn(w),w))
 print(k)
 for label in ('line','cut'):
  for rng in ('all','2+','2-3','4+'):
   data=collections.defaultdict(lambda:[[],[]])
   for p,q,l,t,d,f,w in L:
    if t not in ('mid',label):continue
    if rng=='2+' and d<2 or rng=='2-3' and d not in [2,3] or rng=='4+' and d<4:continue
    data[p][int(t==label)].append(f)
   def display(data):
    stats=[(np.mean(a,0),np.mean(b,0),len(b)) for a,b in data.values() if a and b]
    if not stats:return
    a,b,n=map(np.array,zip(*stats))
    diff=(b-a)*n[:,None]
    d=diff.sum(0)/sum(n)
    err=(((diff-n[:,None]*d)**2).sum(0)**.5)/sum(n)
    print(label,rng,sum(n),np.round(d,3),np.round(d/(err+1e-3),2))
   display(data)
for k in [1,2]:
 check(k,lambda w:[len(w),cat(w) in ['ch','sh'],cat(w) in ['d','y','s'],cat(w)=='#',cat(w)=='o',prefix(w) in ['a','l','k','t','r'],w[-1] in 'ln',w[-1]=='y'])
