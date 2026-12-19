from explore import *
pairs = defaultdict(list)
for i,words in pages.items():
    for k,(x,w) in enumerate(zip(words,words[1:])):
        for e in sorted(endings):
            if w.endswith(e) and len(w)>len(e) and w[-len(e)-1] in 'aoi':
                pairs[w[:-len(e)]+'m'].append((x,e,i))
def change(x,z):
    if x==z:return '='
    if abs(len(x)-len(z))>1:return '-'
    if len(x)==len(z):
        d=[i for i in range(len(x)) if x[i]!=z[i]]
        if len(d)==1:
            i=d[0]
            return f'{i}{z[i]}>{x[i]}'
    else:
        a,b = (x,z) if len(x)<len(z) else (z,x)
        for i in range(len(b)):
            if a==b[:i]+b[i+1:]:return 'D' if len(x)<len(z) else 'I'
    return '-'
def hyp(x,y):
    return [(e,change(x,z),i,z) for z,e,i in pairs[y] if change(x,z)!='-']
def family(y):
    return {'R':'r','I':'in','L':'in' if y[-2]=='i' else 'l'}
if __name__ == '__main__':
    for b in sorted(set(b for b,_,_,_ in notes)):
       a = [(x,y,hyp(x,y))for book,n,x,y in notes if book==b]
       exact=sum(any(c=='=' for e,c,i,z in m) for x,y,m in a)
       if exact!=8:
           print(b,exact,end=' ')
           for typ in ['R','I','L','M']:
               t=[[c for e,c,i,z in m if typ=='M' or e==family(y)[typ]] for x,y,m in a]
               print(typ, *[sum(any(f(v)for v in tt)for tt in t) for f in (lambda v:v=='=',lambda v:v not in 'DI',lambda v:True)],end='  ')
           print([[(e,c) for e,c,i,z in m]for x,y,m in a if len(m)==1 and m[0][1]!='='])
