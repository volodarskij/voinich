# -*- coding: utf-8 -*-
"""
ПОЛНЫЙ ПРОГОН привязки текст↔изображение (гербарий f1-f57, 112 фолио).
Вход: analysis/herbal_features.json — визуальная классификация (агенты по сканам).
Для каждого визуального признака (цвет цветка, форма листа, тип корня) ищем СЛОВА-ЯКОРЯ:
редкие в корпусе, но обогащённые на фолио с этим признаком. Значимость — перестановочный
нуль-тест (перемешиваем привязку признака к фолио N раз, смотрим, бьёт ли реальное обогащение шум).
Настоящий кандидат-якорь = слово, чьё обогащение в группе значимо выше случайного.
"""
import os, sys, json, collections, random, math
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2025)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,"analysis","corpus.json")
FEAT=os.path.join(BASE,"analysis","herbal_features.json")

def load_text():
    d=json.load(open(CORPUS,encoding='utf-8'))
    by=collections.defaultdict(list); lang=collections.defaultdict(collections.Counter)
    for ln in d['lines']:
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            by[ln['folio']].append(w)
        lang[ln['folio']][ln.get('lang','?')]+=1
    folang={fo:c.most_common(1)[0][0] for fo,c in lang.items()}
    return by, folang

def word_folios(by, folios):
    """множество фолио, где встречается каждое слово (в пределах гербария)."""
    wf=collections.defaultdict(set); gf=collections.Counter()
    for fo in folios:
        for w in set(by.get(fo,[])): wf[w].add(fo)
        for w in by.get(fo,[]): gf[w]+=1
    return wf, gf

def enrichment(group, wf, allf):
    """для группы фолио: слова, обогащённые внутри неё.
    score = (доля фолио группы со словом) - (доля прочих фолио со словом), с фильтром редкости."""
    G=set(group); O=set(allf)-G; nG=len(G); nO=len(O)
    cand=[]
    for w,fols in wf.items():
        inG=len(fols & G); inO=len(fols & O)
        if inG<2: continue                    # минимум на 2 фолио группы
        pG=inG/nG; pO=inO/nO if nO else 0
        # гипергеометрический хвост (приближённо через разницу долей + вес редкости)
        score=pG-pO
        cand.append((score,inG,inO,w))
    cand.sort(reverse=True)
    return cand

def best_score(group, wf, allf):
    c=enrichment(group,wf,allf)
    return c[0][0] if c else 0

def main():
    if not os.path.exists(FEAT):
        print("НЕТ herbal_features.json — сначала собрать выводы агентов в этот файл."); return
    feats=json.load(open(FEAT,encoding='utf-8'))
    by, folang=load_text()
    folios=[fo for fo in feats if by.get(fo) and feats[fo].get('is_single_plant')]
    # страты по языку Каррье (A/B) для контроля конфаунда
    strata=collections.defaultdict(list)
    for fo in folios: strata[folang.get(fo,'?')].append(fo)
    print(f"Фолио с растением и текстом: {len(folios)} | языки: "
          + ", ".join(f"{k}:{len(v)}" for k,v in strata.items())+"\n")
    wf,gf=word_folios(by, folios)

    def strat_perm(fols):
        """перемешать метку признака ВНУТРИ каждого языка (сохранить A/B-структуру)."""
        by_str=collections.Counter(folang.get(f,'?') for f in fols)
        g=[]
        for st,k in by_str.items():
            g+=random.sample(strata[st], min(k,len(strata[st])))
        return g

    NT=0; hits=[]
    for dim in ['flower_color','flower_shape','leaf_shape','root_type']:
        groups=collections.defaultdict(list)
        for fo in folios:
            v=feats[fo].get(dim)
            if v and v not in ('none','none_visible'): groups[v].append(fo)
        print(f"===== признак «{dim}» =====")
        for val,fols in sorted(groups.items(), key=lambda x:-len(x[1])):
            if len(fols)<3: continue
            NT+=1
            cand=enrichment(fols, wf, folios);
            if not cand: continue
            real=cand[0][0]
            # обычный нуль
            null=[best_score(random.sample(folios,len(fols)),wf,folios) for _ in range(300)]
            p=sum(1 for x in null if x>=real)/len(null)
            # СТРАТИФИЦИРОВАННЫЙ нуль (контроль A/B)
            nulls=[best_score(strat_perm(fols),wf,folios) for _ in range(300)]
            ps=sum(1 for x in nulls if x>=real)/len(nulls)
            # состав языка группы
            lc=collections.Counter(folang.get(f,'?') for f in fols)
            langstr="/".join(f"{k}:{v}" for k,v in sorted(lc.items()))
            flag="  <== ПЕРЕЖИЛ A/B-контроль" if ps<0.05 else ("  (p<.05 но A/B-конфаунд)" if p<0.05 else "")
            print(f"  «{val}» ({len(fols)}ф, {langstr}): скор={real:.3f} | p={p:.3f} | p_strat={ps:.3f}{flag}")
            print(f"     топ: "+", ".join(f"{w}[{inG}/{inG+inO}ф]" for _,inG,inO,w in cand[:5]))
            if ps<0.05: hits.append((dim,val,cand[0][3],real,ps,len(fols)))
        print()
    print(f"Всего тестов: {NT} | Бонферрони-порог p<{0.05/NT:.4f}")
    print(f"Пережили СТРАТИФ. A/B-контроль (p_strat<0.05): {len(hits)}")
    for dim,val,w,sc,ps,n in sorted(hits,key=lambda x:x[4]):
        bonf="  [+Бонферрони]" if ps<0.05/NT else ""
        print(f"   {dim}={val} -> '{w}' (n={n}ф, скор={sc:.2f}, p_strat={ps:.3f}){bonf}")
    print("\nЧТЕНИЕ: только пережившие A/B-контроль И Бонферрони — реальные кандидаты-якоря.")

if __name__=='__main__':
    main()
