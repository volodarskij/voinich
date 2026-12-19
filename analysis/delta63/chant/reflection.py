"""What information does a reflected triple repetition contribute?"""
from cross import *
def directions():
    patterns=[];breakdown=[]
    refs=load_bank()
    for v in ('IT','ZL','ZL+'):
        for p,s,loc in lines(v):
            if 'f108r.49:5.4' not in loc:continue
            i=loc.index('f108r.49:5.4')
            token=s[i:i+21];assert token=='ekoqyde'*3
            forward=token[::-1]
            assert forward=='edyqoke'*3
            antiphon=refs['chant.113197a']
            j=antiphon.index('sanctus'*3)
            assert antiphon[j-8:j]=='seraphim'
            for mode,t,a,keyless in [('reverse',MASS,s[i:],False),('forward',antiphon[j-8:],s[:i+29][::-1],True)]:
                core_start=8 if mode=='forward' else 0
                cipher=a[core_start:core_start+21]
                goal=t[core_start:core_start+21]
                assert goal=='sanctus'*3
                key=dict(zip(cipher,goal))
                assert len(set(key.values()))==len(key)==6 and prior.read(cipher,key)==goal
                # Assign all as yet unused letters outside the shared 21 positions.
                for x,y in zip(a[:29],t[:29]):
                    if x not in key and y not in key.values():key[x]=y
                letter=prior.read(a,key)
                seen=set(cipher);seen_y=set(goal)
                for pos,(x,y) in enumerate(zip(a[:40],t[:40])):
                    value=prior.read(x,key)
                    if core_start<=pos<core_start+21:kind='repeat'
                    elif x in seen or y in seen_y:kind='forced' if value==y else 'conflict'
                    else:kind='assigned' if pos<29 else 'unassigned'
                    if pos<29:seen.add(x);seen_y.add(y)
                    breakdown.append((v,mode,pos+1,x,y,value,kind))
                if (v,mode)==('ZL','forward'):
                    assert letter[:29]=='sertphim'+'sanctus'*3 and letter[29]=='t' and t[29]=='p'
                patterns.append((v,mode,cipher[:7],''.join(key[c] for c in 'ekoqyd'),a[:39],letter[:39],t[:39],''.join(sorted(key)),''.join(key[c] for c in sorted(key))))
    tsv(B/'mirror.tsv','version reading cycle for_ekoqyd observed selected proposed from to',patterns)
    tsv(B/'mirror_checks.tsv','version reading position given wanted read constraint',breakdown)
def library():
    lib=dict(zip((r['source'] for r in read_tsv(OUT/'catalog.tsv')),(ROOT/'corpus/book.txt').read_text().splitlines()))
    lib.update(load_bank());rows=[]
    for name,q in lib.items():
        for m in re.finditer(r'(?=(.{7})\1\1)',q):
            word=m.group(1)
            if word[0]!=word[-1] or len(set(word))!=6:continue
            x=m.start()
            rows.append((name,x,word,q[max(0,x-14):x],q[x+21:x+35]))
    print(len(rows),Counter(row[2] for row in rows).most_common(10))
    tsv(B/'tripled.tsv','source offset unit previous next',rows)
if __name__=='__main__':directions();library()
