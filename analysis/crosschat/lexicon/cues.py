from bridge import *
for ed in ('ZL','IT'):
    data,base=collect(ed)
    for a,b in [('shor','sor'),('qokey','qotchy'),('oiin','otaiin'),('okchey','oky')]:
        vec=defaultdict(lambda:np.zeros(4))
        for j,(lang,w) in enumerate([('A',a),('A',b),('B',a),('B',b)]):
            for d,p,u,line in data[lang,w]:
                n=sum(1 for h,*_ in data[lang,w] if d==h)
                for k,v in [('first',u[:2]),('last',u[-2:])]:
                    vec[d,k,v][j]+=1/n
        f=lambda t:(t[0]-t[1])*(t[2]-t[3])
        print(ed,a,b,[(k,np.round(v,2).tolist()) for k,v in sorted(vec.items(),key=lambda z:-f(z[1]))[:3]])
