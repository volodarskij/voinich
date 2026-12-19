from edge import *
def calc():
 raw={r['sample']:r for r in load(D/'read/x.tsv')}
 key=load(D/'key.tsv')
 assert sorted(raw)==sorted(t['sample']for t in key)
 data={}
 for k in key:
  r=raw[k['sample']]
  v=int(r['tip'])-int(r['body'])
  data[k['line']]=dict(**k,value=v,flag=int(v>=55),conf=r['confidence'])
 pairs=[]
 for m in load(D/'matches.tsv'):
  a,b=data[m['case']],data[m['control']]
  pairs.append(dict(**m,home=a['q'],a=a['ZL'],b=b['ZL'],case_x=a['value'],control_x=b['value'],win=b['flag']-a['flag']))
 write(D/'observed.tsv',list(data.values()));write(D/'paired.tsv',pairs)
 exact=[]
 for t in data.values():
  if t['first']=='1':continue
  for s in data.values():
   if s['first']=='1' and s['q']==t['q'] and s['ZL']==t['ZL']:
    exact.append(dict(word=s['ZL'],q=s['q'],line=t['line'],ctrl=s['line'],x=t['value'],y=s['value'],diff=s['value']-t['value']))
 write(D/'exact.tsv',exact)
 stats=[]
 for subset,sel in [('all',lambda t:True),('local',lambda t:t['local']=='1'),('same',lambda t:all(data[t[k]]['ZL']==data[t[k]]['IT']for k in ('case','control'))),('ch',lambda t:t['a'].startswith(('pch','psh'))),('other',lambda t:not t['a'].startswith(('pch','psh')))]:
  v=[t for t in pairs if sel(t)]
  cases={t['case']for t in v};ctrl={t['control']for t in v}
  stats.append(dict(subset=subset,n=len(v),case=sum(data[k]['flag']for k in cases),ctrl_n=len(ctrl),ctrl=sum(data[k]['flag']for k in ctrl),wins=sum(t['win']>0 for t in v),loss=sum(t['win']<0 for t in v),ties=sum(t['win']==0 for t in v)))
 write(D/'score.tsv',stats)
 views=[]
 for r in data.values():
  if r['line'] in ('f79r.21','f80v.30') or (r['first']=='0' and (r['flag'] or any(e['line']==r['line']for e in exact))):
   f=fol(r['page']);name=r['line'];g=next(v[3]for v in f['lines'] if v[0]==name)
   x=max(0,g[0]-400);y=max(0,g[1]-205)
   region=f'{x},{y},{min(2250,f["width"]-x)},{min(f["height"]-y,550)}'
   views.append(('edge/views/'+name,url(r['page'],region,'1200,')))
 fetch(views,'edge/images.tsv')
if __name__=='__main__':calc()
