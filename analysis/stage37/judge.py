from chain import *
def vote():
 pages={r['id']:r['p']for r in load(D/'candidates.tsv')}
 votes=[{r['sample']:r for r in load(D/name/'result.tsv')}for name in ['jury','second']]
 result=[]
 for t in load(D/'key.tsv'):
  d=t.copy()
  for i,v in enumerate(votes,1):
   r=v[t['sample']];rank=r['ranking'].split()
   assert sorted(rank)==sorted(pages)
   d.update({f'rank{i}':1+rank.index(t['expected']),f'top{i}':pages[rank[0]],f'confidence{i}':r['confidence']})
  result.append(d)
 write(D/'vote.tsv',result)
def locate():
 data=[];out=[]
 for book in FILES:
  pairs,_,_,_,_=build(book)
  for key,ts in pairs.items():
   for use in (False,True):
    ps={t['page'] for t in ts if t['section']=='P'}
    hs=sorted({t['page']for t in ts if t['section']=='H'and(not use or t['hand']=='1')})
    if len(hs)<2:continue
    q=Counter(fol(p)['quire']for p in hs)
    b=Counter(fol(p)['bifolio']for p in hs if fol(p)['bifolio'])
    data.append(dict(book=book,hand='1' if use else 'all',key=key,n=len(hs),p=len(ps),quire=max(q.values()),sheet=max(b.values(),default=0),herbal=' '.join(hs),bifolia=' '.join(str(fol(p)['bifolio'])for p in hs),pharma=' '.join(sorted(ps))))
  for hand in ('all','1'):
   base=[t for t in data if t['book']==book and t['hand']==hand]
   ref=next(t for t in base if t['key']=='qokol daiin')
   for condition in (0,1,2):
    for typ,ok in [('two_plus',lambda k:True),('same_n',lambda k:k==ref['n']),('near',lambda k:abs(k-ref['n'])<=1)]:
     a=[t for t in base if ok(t['n'])and t['p']>=condition]
     out.append(dict(book=book,hand=hand,minP=condition,set=typ,n=len(a),on_sheet=sum(x['sheet']>1 for x in a),in_quire=sum(x['quire']>=ref['quire']for x in a),both=sum(x['sheet']>1 and x['quire']>=ref['quire']for x in a)))
 write(D/'bifolia.tsv',data);write(D/'concentration.tsv',out)
if __name__=='__main__':vote();locate()
