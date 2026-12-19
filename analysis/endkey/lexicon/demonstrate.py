"""One exact non-erasing word-preserving key for the two overlapping grids."""
from verbs import *
from optimize import assignment
from follow import controls,model,baseline,score,GROUP,ENDS
from math import log2
import json
def choose(eligible,med):
    pat=patterns(AA,EE)
    ans=[];lemmas={};seen=set();stems=set()
    for name in NEED:
        ps,words=pat[name]
        def ranking(p):
            x=[med[p+s] for s in words]
            return -min(x),-sum(map(log2,x)),p
        prefixes=sorted(eligible[name],key=ranking)
        if name=='B':prefixes=['habe','tene']+[p for p in prefixes if p not in ('habe','tene')]
        chosen=0
        for p in prefixes:
            if p not in eligible[name] or seen.intersection(p+s for s in words) or stems.intersection(p+x for x in ps):continue
            lemma=sorted(eligible[name][p]-lemmas.keys())
            if not lemma:continue
            lemmas[lemma[0]]=p;stems.update(p+x for x in ps)
            seen.update(p+s for s in words)
            ans.append((name,0,p));chosen+=1
            if chosen==NEED[name]:break
        assert chosen==NEED[name],(name,chosen)
    assert len(lemmas)==34 and len(stems)==42 and len(seen)==234
    names={t+s:l for l,t in lemmas.items() for name,v,p in ans if t==p for s in pat[name][1]}
    return ans,names

def main():
    freq,med,verbs=collect()
    obs=controls();train=obs['open56']
    src=list(csv.DictReader((L.parent/'overlap/certificate.tsv').open(),delimiter='\t'))
    prior=[]
    for cid in sorted(set(r['id'] for r in src)):
        rows=[r for r in src if r['id']==cid]
        gaps=[r['example_reading'] for r in rows if int(r['dictionary_count'])==0]
        print(cid,len(gaps),'missing before',[(w,freq.get(w),med.get(w)) for w in gaps])
        for r in rows:
            w=r['example_reading']
            prior.append([cid,r['word'],w,r['dictionary_count'],freq.get(w,'-'),med.get(w,'-')])
    write('previous.tsv','id word example_reading bank_count all_frequency medieval_frequency',prior)
    slots=valid(AA,EE,verbs);ok=restrict(slots,AA,EE,med)
    roles,names=choose(ok,med)
    ps,ts,reads=assignment(AA,EE,roles)
    assert len(reads)==234 and min(med[w] for w in reads.values())>0
    assert all(w in verbs[names[w]] for w in reads.values())
    case=[(w,reads[w]) for w in 'qokeedy qokedy oteedy qokar qotaiin qokey qokeey'.split()]
    print('one witness',case,'distinct',len(set(reads.values())),'min medieval count',min(med[w] for w in reads.values()))
    print('heads',ps,'ends',ts)
    print('eligible',[(k,len(v)) for k,v in ok.items()])
    print('B group',sorted(ok['B']))
    write('exact.tsv','word example_reading lexeme all_frequency medieval_frequency open56 ZL IT',[[w,x,names[x],freq[x],med[x],*[t[w] for t in obs.values()]] for w,x in sorted(reads.items())])
    write('blocks.tsv','kind surface reading',[[label,w,x] for label,t in [('start',ps),('end',ts)] for w,x in sorted(t.items())])
    base=baseline(train,GROUP)
    allsets=list(csv.DictReader((L.parent/'overlap/variants.tsv').open(),delimiter='\t'))
    report=[]
    for desc,bank in [('all',freq),('medieval',med)]:
        for cls in ['exact','6','7']:
            if cls=='exact':models={'exact':model(bank,{p:ps[p] for p in GROUP},ts)}
            else:
                models={r['variant']:model(bank,{p:r[p] for p in GROUP},{s:r[s].replace('∅','') for s in ENDS}) for r in allsets if r['variant'].startswith(cls)}
            key=max(models,key=lambda k:score(train,GROUP,models[k]))
            for src,sample in obs.items():
                def gain(k):return (score(sample,GROUP,models[k])-score(sample,GROUP,base))/n
                def hits(dis):return sum(sample[p+max(ENDS,key=lambda s:dis[p][s])] for p in GROUP)
                n=sum(sample[p+s] for p in GROUP for s in ENDS)
                best=max(models,key=gain)
                item=[desc,cls,src,n,key,hits(models[key]),hits(base),round(gain(key),6),best,round(gain(best),6)]
                print(*item)
                report.append(item)
    write('external.tsv','bank group sample n chosen hits baseline bits_gain oracle oracle_bits',report)
    possible=[(p,t) for p in slots['D'] for t in slots['E'] if t.startswith(p) and t!=p]
    print('ot+chy extension same-lemma rows',len(possible),sorted(possible)[:20])
if __name__=='__main__':main()
