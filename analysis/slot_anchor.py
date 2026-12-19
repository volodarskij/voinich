# -*- coding: utf-8 -*-
"""
СЛЕДСТВИЕ комбинаторного вывода: атом смысла — не слово, а ЗНАЧЕНИЕ СЛОТА (позиция колеса).
Word-level image-anchor провалился, т.к. слово = комбинация. Тестируем: обогащено ли конкретное
значение слота (префикс P:.., ядро S:.., суффикс F:..) на фолио с визуальным признаком.
Контроли как в полном прогоне: перестановочный нуль + A/B-стратификация + Бонферрони.
Если слот-значение переживёт всё — это кандидат «позиция колеса → концепт» (напр. суффикс=цвет).
"""
import os, sys, json, collections, random, re
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paradigm import seg
random.seed(2025)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
FEAT=os.path.join(BASE,"analysis","herbal_features.json")
CORPUS=os.path.join(BASE,"analysis","corpus.json")

def load():
    d=json.load(open(CORPUS,encoding='utf-8'))
    text=collections.defaultdict(list); lang=collections.defaultdict(collections.Counter)
    for ln in d['lines']:
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            p,st,sf=seg(w)
            toks=[]
            if p: toks.append('P:'+p)
            if st: toks.append('S:'+st)
            if sf: toks.append('F:'+sf)
            text[ln['folio']] += toks
        lang[ln['folio']][ln.get('lang','?')]+=1
    folang={f:c.most_common(1)[0][0] for f,c in lang.items()}
    return text, folang

def enrich(group, wf, allf):
    G=set(group); O=set(allf)-G; nG=len(G); nO=len(O)
    out=[]
    for w,fs in wf.items():
        inG=len(fs&G); inO=len(fs&O)
        if inG<3: continue                 # слот-значение хотя бы на 3 фолио группы
        out.append((inG/nG-(inO/nO if nO else 0), inG, inO, w))
    out.sort(reverse=True); return out
def best(g,wf,allf):
    c=enrich(g,wf,allf); return c[0][0] if c else 0

def main():
    feats=json.load(open(FEAT,encoding='utf-8'))
    text, folang = load()
    folios=[f for f in feats if text.get(f) and feats[f].get('is_single_plant')]
    strata=collections.defaultdict(list)
    for f in folios: strata[folang.get(f,'?')].append(f)
    wf=collections.defaultdict(set); allf=set(folios)
    for f in folios:
        for t in set(text[f]): wf[t].add(f)
    print(f"Фолио: {len(folios)} | слот-значений-типов: {len(wf)} | языки: "
          + ", ".join(f'{k}:{len(v)}' for k,v in strata.items())+"\n")

    def strat_perm(fols):
        bs=collections.Counter(folang.get(f,'?') for f in fols); g=[]
        for st,k in bs.items(): g+=random.sample(strata[st],min(k,len(strata[st])))
        return g

    NT=0; hits=[]
    for dim in ['flower_color','leaf_shape','root_type','flower_shape']:
        groups=collections.defaultdict(list)
        for f in folios:
            v=feats[f].get(dim)
            if v and v not in ('none','none_visible'): groups[v].append(f)
        print(f"===== {dim} =====")
        for val,fols in sorted(groups.items(),key=lambda x:-len(x[1])):
            if len(fols)<4: continue
            NT+=1
            cand=enrich(fols,wf,allf)
            if not cand: continue
            real=cand[0][0]
            null=[best(random.sample(folios,len(fols)),wf,allf) for _ in range(300)]
            p=sum(1 for x in null if x>=real)/len(null)
            ns=[best(strat_perm(fols),wf,allf) for _ in range(300)]
            ps=sum(1 for x in ns if x>=real)/len(ns)
            flag="  <== ПЕРЕЖИЛ A/B" if ps<0.05 else ("  (A/B-конфаунд)" if p<0.05 else "")
            print(f"  «{val}» ({len(fols)}ф): скор={real:.3f} p={p:.3f} p_strat={ps:.3f}{flag}")
            print(f"     топ слот-значений: "+", ".join(f"{w}[{iG}/{iG+iO}ф]" for _,iG,iO,w in cand[:5]))
            if ps<0.05: hits.append((dim,val,cand[0][3],real,ps,len(fols)))
        print()
    print(f"Тестов: {NT} | Бонферрони p<{0.05/max(NT,1):.4f}")
    print("Пережили A/B-контроль:", len(hits))
    for dim,val,w,sc,ps,n in sorted(hits,key=lambda x:x[4]):
        bf="  [+Бонферрони]" if ps<0.05/max(NT,1) else ""
        print(f"   {dim}={val} -> слот {w} (n={n}, скор={sc:.2f}, p_strat={ps:.3f}){bf}")

if __name__=='__main__':
    main()
