"""Exact conditional renaming. Unassigned letters do not change under a reshuffle
because the ten letters removed from each side form the same multiset."""
from corpus import *
from ambiguity import titles
import subprocess,tempfile
def calculate():
    code=read('unseen_codes.tsv');obs=read('unseen_readings.tsv');fixed=read('unseen_assignments.tsv')
    header=[''.join(w[j] for w in t.split()) for t in titles for j in (0,1)]
    inp=[];details=[];lookup={}
    for s in obs:
        if not s['left']:continue
        i=s['id'];a=s['address'];target=SIG[pg(a)]
        assert target in (1,2)
        for f,name in enumerate(('signs','months')):
            pair=[];ctx=[]
            for j,col in enumerate(('left','right')):
                label=s[col]
                known=[r for r in fixed if r['id']==i and r[col]==label]
                if known:
                    x=known[0]['page'];k=SIG[x]
                    assert titles[f].split()[k][j]==s[name][j]
                    pair.append(k);ctx.append(known[0]['address'])
                else:
                    # Recompute the free letter after omitting all training assignments.
                    from ambiguity import ABC
                    chosen=Counter(header[2*f+j])
                    rest=[v for t in range(3) for v in ABC if chosen[v]<=t]
                    free=sorted(q['output'] for q in code if q['side']==str(j) and q['id']==i and q['candidate']==name and q['required']=='0')
                    c=rest[free.index(label)];assert c==s[name][j]
                    pair.append(ord(c));ctx.append('_'+c)
            inp.append([int(i)-1,target,f,*pair,int(i=='3' and a=='f71v.7')])
            details.append([i,a,s['raw'],s['left'],s['right'],name,*ctx,s[name],titles[f].split()[target][:2]])
    table('sources.tsv','id test label left right list left_from right_from result expected',details)
    with tempfile.TemporaryDirectory() as tmp:
        exe=tmp+'/rename'
        subprocess.run(['g++','-std=c++17','-O3',str(HERE/'rename.cpp'),'-o',exe],check=True)
        data='\n'.join(header+[' '.join(map(str,x)) for x in inp])+'\n'
        r=subprocess.run([exe],input=data,text=True,stdout=subprocess.PIPE,check=True)
    byletter=Counter(header[1]);p=sum(q*(q-1) for q in byletter.values())/90
    results=[]
    for line in r.stdout.splitlines():
        fixedonly,stage,a,b,c,spot=map(int,line.split())
        assert a+b+c==3628800 and abs(spot/3628800-p)<1e-10
        group=('signs','months')[stage//4] if stage<8 else ['signs','months','both'][stage-8]
        results.append((fixedonly,group,(stage%4+1 if stage<8 else 'best'),a,b,c,(b+c)/3628800,c/3628800,spot,p))
    table('renaming.tsv','pinned_only list split none one two fraction_any fraction_both hits_f71v7 prob_f71v7',results)
if __name__=='__main__':calculate()
