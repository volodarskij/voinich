# -*- coding: utf-8 -*-
"""
НОВОЕ СЕМЕЙСТВО: обучаемое разворачивание (verbose expansion), с held-out защитой.
Каждая глиф-единица Войнича -> фрагмент 1-2 буквы целевого языка; таблица подбирается
hill-climb'ом на части A (train), проверяется на части B (held-out).
Реальная дешифровка: высокий скор И на train, И на held-out (таблица генерализует).
Переобучение: train высокий, held-out низкий -> отвергнуть.
Контроль: случайные таблицы.
"""
import re, math, collections, os, random, json
random.seed(11)
from verify_lang import clean, LM
from subsolver import tri_logp_avg
REF=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ref"
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"
MULTI=['cth','ckh','cph','cfh','ch','sh']

def units(w):
    o=[];i=0
    while i<len(w):
        for m in MULTI:
            if w.startswith(m,i): o.append(m);i+=len(m);break
        else: o.append(w[i]);i+=1
    return o

def load_units():
    d=json.load(open(CORPUS,encoding='utf-8'))
    toks=[w for ln in d['lines'] for w in ln['words'] if '?' not in w and '*' not in w]
    seq=[]
    for w in toks: seq.append(tuple(units(w))); seq.append((' ',))
    # инвентарь частых единиц
    fr=collections.Counter(u for t in seq for u in t if u!=' ')
    inv=[u for u,_ in fr.most_common(38)]
    return seq, inv

def lang(name):
    raw=open(os.path.join(REF,name+'.txt'),encoding='utf-8',errors='ignore').read()
    c=clean(raw); c=c[len(c)//10:len(c)//10+300000]
    return LM(c,3), c

def frag_inventory(c):
    """частые 1-2 буквенные фрагменты языка (кандидаты значений единиц)."""
    uni=collections.Counter(re.sub(r'[^a-z]','',c))
    bi=collections.Counter(a+b for a,b in zip(c,c[1:]) if a.isalpha() and b.isalpha())
    frags=[x for x,_ in uni.most_common(12)]+[x for x,_ in bi.most_common(30)]
    return frags

def decode(seq, table):
    out=[]
    for t in seq:
        if t==(' ',): out.append(' ')
        else: out.append(''.join(table.get(u,'') for u in t))
    return ''.join(out)

def score_text(lm, s):
    s=re.sub(r'\s+',' ',s); tot=0;cnt=0
    for i in range(len(s)-2):
        g=s[i:i+3]; tot+=math.log2((lm.gram.get(g,0)+1)/(lm.ctx.get(g[:2],0)+lm.V)); cnt+=1
    return tot/cnt if cnt else -99

def hillclimb(seqA, seqB, lm, inv, frags, restarts=3, iters=2500):
    best=(-1e9,-1e9,None)
    for r in range(restarts):
        table={u:random.choice(frags) for u in inv}
        sA=score_text(lm,decode(seqA,table))
        for _ in range(iters):
            u=random.choice(inv); old=table[u]; table[u]=random.choice(frags)
            n=score_text(lm,decode(seqA,table))
            if n>sA: sA=n
            else: table[u]=old
        sB=score_text(lm,decode(seqB,table))   # held-out
        if sA>best[0]: best=(sA,sB,dict(table))
    return best

def main():
    import sys
    seq, inv=load_units()
    seqA=seq[:2800]; seqB=seq[2800:5200]
    print(f"Единиц в инвентаре: {len(inv)}: {inv[:15]}...",flush=True)
    print("\nОбучаемое разворачивание (train / HELD-OUT / случайн.контроль), цель=self:",flush=True)
    for name in ['latin','polish','italian']:
        lm,c=lang(name); self_sc=tri_logp_avg(lm,c[:12000]); frags=frag_inventory(c)
        sA,sB,table=hillclimb(seqA,seqB,lm,inv,frags,restarts=2,iters=700)
        # контроль: случайная таблица, её held-out
        ctrl=[]
        for _ in range(15):
            t={u:random.choice(frags) for u in inv}
            ctrl.append(score_text(lm,decode(seqB,t)))
        import statistics; cm=statistics.mean(ctrl)
        gen = sB>cm+0.3 and sB>self_sc-0.7
        print(f"  {name:9s}: train={sA:.2f}  held-out={sB:.2f}  случайн={cm:.2f}  self={self_sc:.2f}"
              f"  {'<<< ГЕНЕРАЛИЗУЕТ!' if gen else '(переобучение/нет сигнала)'}",flush=True)
        if name=='latin':
            print(f"     пример: qokeedy->{decode([tuple(units('qokeedy'))],table)!r}"
                  f" daiin->{decode([tuple(units('daiin'))],table)!r}",flush=True)
            # РЕШАЮЩАЯ ПРОВЕРКА: доля РЕАЛЬНЫХ латинских слов в выходе
            latwords=set(re.findall(r'[a-z]+',c))
            dec=decode(seqB,table)
            outw=[w for w in dec.split() if w]
            realfrac=sum(1 for w in outw if w in latwords)/max(1,len(outw))
            # контроль: доля настоящих слов в самом латинском тексте (верхняя граница)
            ctrlw=c[:30000].split(); ctrlfrac=sum(1 for w in ctrlw if w in latwords)/len(ctrlw)
            print(f"     СЛОВАРНАЯ ПРОВЕРКА: реальных лат. слов в выходе {realfrac:.1%} "
                  f"| в настоящей латыни {ctrlfrac:.1%} | примеры выхода: {outw[:8]}",flush=True)
            print(f"     ВЕРДИКТ: {'НАСТОЯЩИЕ СЛОВА' if realfrac>0.3 else 'ЛОЖНЫЙ ХИТ — латинообразный шум, не слова'}",flush=True)

if __name__=='__main__':
    main()
