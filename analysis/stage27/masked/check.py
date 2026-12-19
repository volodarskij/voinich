"""Cross-quire masked EVA symbol prediction. Standard library only."""
from pathlib import Path
from collections import Counter,defaultdict
import sys, math, csv
from statistics import mean
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent))
from switch.check import ZL, IT, EO, read_ivtff

def dataset(path, infer=False):
    meta,pages=read_ivtff(path)
    # Map each P0 to its IVTFF locus, including numbered lines with intervening labels.
    keys=defaultdict(list)
    from switch.check import P0
    for line in path.read_text(encoding='utf-8').splitlines():
        if m:=P0.match(line):
            keys[m[1]].append(m[1]+'.'+m[2])
    rows=[]
    groups=defaultdict(lambda:defaultdict(set))
    for f,lines in pages.items():
        q,section,lang,hand=meta[f]
        if lang not in ('A','B'):continue
        assert len(lines)==len(keys[f])
        seen=Counter()
        for r in lines:
            for word in r:
                if len(EO.findall(word))==1:
                    m=EO.search(word)
                    seen[word[:m.start(2)]+'X'+word[m.end(2):],m[2]]+=1
        byletter={x:sum(c for (_,v),c in seen.items() if v==x) for x in ('e','o')}
        for locus,row in zip(keys[f],lines):
            for w in row:
                if len(EO.findall(w))!=1:continue
                m=EO.search(w)
                mask=w[:m.start(2)]+'X'+w[m.end(2):]
                tail=(w[m.end(2):]+'##')[:2]
                label=lang
                if infer:
                    # No target, or another occurrence of its whole masked form, in the page cue.
                    e,o=(byletter[x]-seen[mask,x] for x in 'eo')
                    label='E' if e>o else ('O' if e<o else 'tie')
                rows.append((q,label,mask,tail,int(m[2]=='e')))
                groups[f,mask][m[2]].add(locus)
    return rows,groups

def save(name,rows):
    with (BASE/name).open('w',encoding='utf-8',newline='') as stream:
        wr=csv.DictWriter(stream,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n')
        wr.writeheader()
        wr.writerows(rows)

def evaluate(rows,source):
    scores=defaultdict(list)
    for test in sorted({x[0] for x in rows}):
        n,c=Counter(),Counter()
        for q,l,m,t,y in rows:
            if q==test: continue
            for key in ['all',l,('t',t),(l,t,'tail'),(l,m,'word'),('seen',m)]:
                n[key]+=1
                c[key]+=y
        def rate(key,prior):
            return (c[key]+2*prior)/(n[key]+2)
        for q,l,m,t,y in rows:
            if q!=test:continue
            base=rate('all',0.5)
            lang=rate(l,base)
            values=dict(global_rate=base,currier=lang,tail=rate(('t',t),base),
                        currier_tail=rate((l,t,'tail'),lang),currier_mask=rate((l,m,'word'),lang))
            for k,p in values.items():
                novelty='seen' if n[('seen',m)] else 'unseen'
                for part in ['all',novelty,'quire_'+q]:
                    scores[part,k].append((int((p>=.5)==y),y,-math.log2(p if y else 1-p)))
    for (subset,method),s in scores.items():
        ok=sum(a for a,_,_ in s)
        hit=[sum(a for a,y,_ in s if y==v) for v in [0,1]]
        total=[sum(y==v for _,y,_ in s) for v in [0,1]]
        yield dict(source=source,subset=subset,method=method,hits=ok,n=len(s),
                   accuracy=round(ok/len(s),6),o_hits=hit[0],o_n=total[0],e_hits=hit[1],e_n=total[1],
                   balanced=round(mean(a/b for a,b in zip(hit,total) if b),6),
                   loss_bits=round(mean(r[-1] for r in s),6))

def main():
    z,gz=dataset(ZL)
    i,gi=dataset(IT)
    save('prediction.tsv',[*evaluate(z,'ZL'),*evaluate(i,'IT')])
    proxy=[]
    for file,name in [(ZL,'ZL'),(IT,'IT')]:
        for row in evaluate(dataset(file,True)[0],name):
            if row['method']=='currier_tail':
                row['method']='other_words_tail'
                proxy.append(row)
    save('no_label.tsv',proxy)
    common=[]
    for f,m in sorted(gz.keys()&gi.keys()):
        e,o=[gz[f,m][a]&gi[f,m][a] for a in 'eo']
        if not e or not o:continue
        fmt=lambda s:','.join(sorted(s,key=lambda t:int(t.split('.')[1])))
        common.append(dict(page=f,mask=m,e=m.replace('X','e'),o=m.replace('X','o'),
                           e_loci=fmt(e),o_loci=fmt(o),same_line=fmt(e&o)))
    save('counterexamples.tsv',common)
    print('Same page and mask, both editions',len(common),'on',len({x['page'] for x in common}),'sides')
    print('Including same locus',sum(bool(x['same_line']) for x in common))
    contrast=[]
    for book,records in [('ZL',z),('IT',i)]:
        counts=defaultdict(Counter)
        for q,l,m,t,y in records: counts[m][l+('e' if y else 'o')]+=1
        for m,ct in sorted(counts.items()):
            if min(ct[l+'o']+ct[l+'e'] for l in 'AB')>=10:
                contrast.append(dict(source=book,mask=m,**{k:ct[k] for k in ('Ae','Ao','Be','Bo')}))
    save('templates.tsv',contrast)

if __name__=='__main__':
    main()
