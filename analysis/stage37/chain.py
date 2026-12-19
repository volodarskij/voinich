from links import *
def triple(w):return {w[i:i+3]for i in range(len(w)-2)}
def build(book):
 pairs=defaultdict(list);pages=defaultdict(set);herb=set();links=defaultdict(set);allcaps={}
 for r in read(book):
  if r.kind=='Lf' and len(r.words)==1 and r.words[0]:allcaps[r.name]=r.words[0]
  if r.kind!='P0':continue
  if r.ill=='H':herb.add(r.p)
  for j,(u,v)in enumerate(zip(r.words,r.words[1:])):
   if len(u)<3 or len(v)<3 or r.cuts[j]!='.':continue
   rep=j+2<len(r.words) and r.words[j+2]==u and r.cuts[j+1]=='.'
   key=u+' '+v
   pairs[key].append(dict(book=book,pair=key,section=r.ill,hand=r.hand,page=r.p,id=r.name+'.w'+str(j+1),rep=int(rep),line=r.raw))
   pages[r.p].add(key)
   if r.ill=='H':
    links[key,False].add(r.p)
    if rep:links[key,True].add(r.p)
 return pairs,pages,links,herb,allcaps
def main():
 allg=load(B/'refs/image_pairs.tsv');full=allg+load(B/'refs/holdout_pairs.tsv')
 out=[];extra=[];details=[];scores=[];labelsets=[];echo=[]
 data={k:build(k) for k in FILES}
 for book,(pairs,pages,links,herb,caps)in data.items():
  g0=sorted(set(t['pharma']for t in allg))
  metrics={}
  for p in g0:
   for h in {t['herbal']for t in allg}:
    sh=pages[p]&pages[h]
    consensus=sh&data['ZL'][1][p]&data['ZL'][1][h]&data['IT'][1][p]&data['IT'][1][h]
    metrics[p,h]=([int(bool(sh)),len(sh),int(bool(consensus)),len(consensus)],None)
  for item in sg(allg,metrics,g0,'exact'):
   item['method']={'rare':'any','word':'n','tri':'both','direct':'n_both'}[item['method']]
   scores.append(dict(book=book,**item))
  for t in full:
   p=t['pharma'];h=t['herbal'];name=t['locus'];cap=caps.get(name,'')
   ok=bool(cap and cap==data['ZL'][4].get(name)==data['IT'][4].get(name)and t['mapping']in ('position','numbered'))
   main=pages[p]&pages[h]
   shared=' | '.join(sorted(main))
   details.append(dict(book=book,frag=t['fragment'],p=p,h=h,word=cap,usable=int(ok),overlap=shared,count=len(main)))
   if not ok:continue
   for mode in ('any','tri','rep','both'):
    rep=mode in ('rep','both');tri=mode in ('tri','both')
    trip=triple(cap)
    paths={a:links[a,rep] for a in sorted(pages[p]) if (not tri or triple(a.split()[0])&trip) and links[a,rep]}
    found=set().union(*paths.values())
    out.append(dict(book=book,mode=mode,frag=t['fragment'],panel=p,locus=name,word=cap,target=h,n=len(found),hit=int(h in found),alone=int(len(found)==1 and h in found),candidates=' '.join(sorted(found)),evidence=' | '.join(k+' → '+','.join(sorted(v)) for k,v in paths.items())))
  echo+=pairs['qokol daiin']
  for k,v in pairs.items():
   if 'P' in {x['section']for x in v} and links[k,True]:
    for t in v:
     if t['section']=='P' or t['rep']:extra.append(t)
  for name,cap in sorted(caps.items()):
   p=name.split('.')[0]
   if not pages.get(p):continue
   for key in pages[p]:
    if triple(cap)&triple(key.split()[0]) and links[key,True]:
     labelsets.append(dict(book=book,id=name,label=cap,key=key,places=' '.join(sorted(links[key,True]))))
 write(D/'chain.tsv',out);write(D/'exact.tsv',details);write(D/'chain_score.tsv',scores);write(D/'qokol.tsv',echo)
 if extra:write(D/'repeats.tsv',extra)
 if labelsets:write(D/'catalog.tsv',sorted(labelsets,key=lambda t:(t['book'],t['id'],t['key'])))
if __name__=='__main__':main()
