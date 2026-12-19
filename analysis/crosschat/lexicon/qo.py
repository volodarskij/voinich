from bench_edge import *
for ed in ['ZL','IT']:
 meta={r.name:r for r in read(ed) if r.kind=='P0'}
 examples=[]
 for part in [True,False]:
  src=sample(ed,False,part)
  # Rebuild from all eligible occurrences for matching across pages
  groups=defaultdict(lambda:defaultdict(list))
  for r in meta.values():
   if (r.q in ['M','T'])!=part:continue
   for i,w in enumerate(r.words[1:-1],1):
    a,b=r.words[i-1],r.words[i+1];m=re.findall('[cs]h',w)
    if len(m)!=1 or not a or not b or r.cuts[i-1:i+1]!=['.','.']:continue
    stem=re.sub('[cs]h','_',w)
    t=(int(m[0]=='sh'),{'Rqo'} if b.startswith('qo') else set(),r.name,i,a,w,b)
    if b.startswith(('qo','o')):
     for label,key in [('tail',(r.q,r.hand,r.lang,stem,b.removeprefix('q'))),('page_o',(r.p,stem)),('exact',(r.p,stem,b.removeprefix('q')))]:
      groups[label][key].append(t)
    groups['position'][r.p,(stem,r.start,3*i//len(r.words))].append(t)
    if i>=2 and i+2<len(r.words) and all(r.words[i-2:i+3]) and r.cuts[i-2:i+2]==['.']*4:
     for z in [-2,-1,1,2]:
      groups[z][r.p,stem].append((t[0],{'Rqo'} if r.words[i+z].startswith('qo') else set()))
  for label,d in groups.items():
   d={(k[0],k):v for k,v in d.items() if len(set(t[0] for t in v))==2}
   print(ed,part,label,test(d,'Rqo')[:4])
  for (p,s),v in src.items():
   for a in v:
    for b in v:
     if a[0]==b[0] or not a[1].__contains__('Rqo') or 'Rqo' in b[1]:continue
     examples.append(dict(p=p,stem=s,expected=a[0],line=a[2],i=a[3],text=' '.join(a[4:]),other=b[2],k=b[3],comparison=' '.join(b[4:])))
 write(D/f'{ed}_qo_pairs.tsv',examples)
