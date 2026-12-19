from height import *
from PIL import Image
out=[];stats=[]
for p in focus:
    f=fol(p);im=np.array(Image.open(D.parent/'stage38/cache'/(p+'.jpg')))[:,:,1]
    units=defaultdict(list)
    for i,c,box,t,*_ in f['glyphs']:units[i].append((c,box,t))
    for i,w in enumerate(f['words']):
        text=w[3] or ''
        if not text.endswith('daiin') or text!=w[4] or not re.fullmatch('[a-z]+',text):continue
        g=units[i]
        if len(g)<5 or ''.join(t[0] for t in g[-5:])!='daiin' or not all(t[1] and t[2]=='T1' for t in g[-5:]):continue
        if text=='daiin' and (not i or w[1]!=f['words'][i-1][1]):continue
        x,y,u,v=g[-5][1];a,b,c,d=g[-4][1]
        h=d-b
        if h<8:continue
        for threshold in (125,155):
            ink=(im[max(0,b-2):d+2,:]<threshold).sum(0)>=2
            def gap(at):
                lo=max(0,at-2*h);hi=at+h
                intervals=re.finditer('0+',''.join(map(str,ink[lo:hi].astype(int))))
                return max([min(m.end()-m.start(),2*h) for m in intervals if lo+m.start()<=at+.3*h and lo+m.end()>=at-.3*h]+[0])
            out.append([p,w[0],text,'free' if text=='daiin' else 'joined',threshold,h,gap(x),gap(a),x,b])
for threshold in (125,155):
    for p in focus+['all']:
        rr=[r for r in out if r[4]==threshold and p in ('all',r[0])]
        for group in ('free','joined','inside'):
            a=[r[7 if group=='inside' else 6]/r[5] for r in rr if group=='inside' or r[3]==group]
            if a:stats.append([threshold,p,group,len(a),*np.round(np.quantile(a,[.25,.5,.75]),3),sum(x>=.75 for x in a)])
save('gaps','page id word type threshold height beforeD beforeA x y',out)
save('ink','threshold page type n q25 median q75 above075',stats)
