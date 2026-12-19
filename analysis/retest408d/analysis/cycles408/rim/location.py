from sectors import *
import json
starts=[13,16,19,23,26,29,32,35,38,41,44,48,52]
heads=[15,0,22,0,28,31,34,37,0,0,47,0]
def records():
    return {int(k.split('.')[1]):z for k,t,u,v,b,z in json.loads((H.parent/'concordance.json').read_text())['rows'] if k.startswith('f67r2.')}
def lines(i):
    return [i,*range(starts[i-1],starts[i]),i+51] if i<=12 else [i+51]
def viewloc(first=1,last=20):
    a=records()
    for i in range(first,last+1):
        for k in lines(i):
            pieces=[]
            for u,_,b in a[k]:
                if not b:pieces.append(f'{u}?')
                else:
                    x1,y1,x2,y2=b
                    p,q=unproject(i,(x1+x2)*.5,(y1+y2)*.5)
                    pieces.append(f'{u}({round(p)},{round(q)})')
            print(k,*pieces)
if __name__=='__main__':viewloc()
