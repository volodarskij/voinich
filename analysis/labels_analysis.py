# -*- coding: utf-8 -*-
"""
Приоритет из КРИТИКА_и_поворот.md #3: метки НИ РАЗУ не анализировались, а это ближайшее
к билингве (картинка=смысл). Тест на СОДЕРЖАНИЕ:
  Если метки несут ИМЕНА (звёзд/растений/знаков) — их лексика должна быть ОТЛИЧНА от
  бегущего текста и разной МЕЖДУ типами (звезда≠растение≠зодиак). "Killer": сильное
  пересечение лексики звёзд/зодиака/растений/текста => это не имена, а тот же поток (labelese).
"""
import os, sys, json, collections, math, random
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2025)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,"analysis","corpus.json")
LABELS=os.path.join(BASE,"analysis","labels.json")

def sec(folio):
    import re
    m=re.match(r'f(\d+)',folio); n=int(m.group(1)) if m else 0
    if n<=66: return 'herbal'
    if n<=73: return 'astro'
    if n<=84: return 'bio'
    if n<=86: return 'cosmo'
    if n<=102: return 'pharma'
    return 'recipes'

def load_running():
    d=json.load(open(CORPUS,encoding='utf-8'))
    run=[]; bysec=collections.defaultdict(list); byfol=collections.defaultdict(list)
    for ln in d['lines']:
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            run.append(w); bysec[sec(ln['folio'])].append(w); byfol[ln['folio']].append(w)
    return run, bysec, byfol

def load_labels():
    d=json.load(open(LABELS,encoding='utf-8'))
    return {t:[i['w'] for i in items if '?' not in i['w']] for t,items in d.items()}

def jaccard(a,b):
    A,B=set(a),set(b)
    return len(A&B)/len(A|B) if A|B else 0

def js(p,q):
    keys=set(p)|set(q); tp=sum(p.values()); tq=sum(q.values())
    P={k:p.get(k,0)/tp for k in keys}; Q={k:q.get(k,0)/tq for k in keys}; M={k:(P[k]+Q[k])/2 for k in keys}
    kl=lambda a,b: sum(a[k]*math.log2(a[k]/b[k]) for k in keys if a[k]>0)
    return 0.5*kl(P,M)+0.5*kl(Q,M)

def main():
    run, bysec, byfol = load_running()
    lab = load_labels()
    runset=set(run); top100=set(w for w,_ in collections.Counter(run).most_common(100))
    print(f"Бегущий текст: {len(run)} токенов, {len(runset)} типов\n")

    print("=== 1. Похожи ли метки на бегущий текст? (labelese) ===")
    print(f"{'тип':5s} {'n':>5} {'уник':>5} {'TT':>5} {'%в топ100 текста':>16} {'%слов есть в тексте':>20}")
    for t in ['Lz','Ls','Lf','L0','Ln','Lt','Cc','Ri','Ro']:
        if t not in lab: continue
        ws=lab[t];
        if not ws: continue
        tt=len(set(ws))/len(ws)
        in100=sum(1 for w in ws if w in top100)/len(ws)
        inrun=sum(1 for w in ws if w in runset)/len(ws)
        print(f"{t:5s} {len(ws):5d} {len(set(ws)):5d} {tt:5.2f} {in100*100:15.1f}% {inrun*100:19.1f}%")
    print("  (если метки — ИМЕНА: TT высокий, %в-топ100 низкий, %есть-в-тексте низкий)")

    print("\n=== 2. KILLER: пересечение лексики типов меток (Jaccard) ===")
    print("  Если звезда≠растение≠зодиак по смыслу — Jaccard должен быть НИЗКИЙ.")
    types=['Lz','Ls','Lf','L0','Ln']
    types=[t for t in types if t in lab and len(set(lab[t]))>10]
    print("       "+" ".join(f"{t:>6}" for t in types)+"   herbal recipes")
    ref={'herbal':bysec['herbal'],'recipes':bysec['recipes']}
    for t in types:
        row=[f"{jaccard(lab[t],lab[u]):6.3f}" for u in types]
        row+=[f"{jaccard(lab[t],ref['herbal']):6.3f}", f"{jaccard(lab[t],ref['recipes']):6.3f}"]
        print(f"  {t:4s} "+" ".join(row))
    # базлайн: Jaccard двух случайных выборок бегущего текста того же размера
    def rand_jac(n1,n2,trials=20):
        v=[]
        for _ in range(trials):
            a=random.sample(run,min(n1,len(run))); b=random.sample(run,min(n2,len(run)))
            v.append(jaccard(a,b))
        return sum(v)/len(v)
    if 'Lz' in lab and 'Ls' in lab:
        base=rand_jac(len(lab['Lz']),len(lab['Ls']))
        print(f"\n  Базлайн (2 случайные выборки текста разм. Lz×Ls): Jaccard≈{base:.3f}")
        print(f"  Lz×Ls реально: {jaccard(lab['Lz'],lab['Ls']):.3f}  -> если ≈базлайна, метки = тот же поток.")

    print("\n=== 2b. РЕШАЮЩИЙ КОНТРОЛЬ ЛОКАЛЬНОСТИ ===")
    print("  Различимость меток = смысл(имена) ИЛИ просто локальность Войнича (hapax+самоподобие)?")
    print("  Сравниваем Jaccard меж-типов-меток с Jaccard двух ЛОКАЛЬНЫХ выборок текста (разные фолио).")
    fols=[f for f,ws in byfol.items() if len(ws)>=40]
    def local_pair_jac(sz, trials=40):
        v=[]
        for _ in range(trials):
            f1,f2=random.sample(fols,2)
            a=random.sample(byfol[f1],min(sz,len(byfol[f1]))); b=random.sample(byfol[f2],min(sz,len(byfol[f2])))
            v.append(jaccard(a,b))
        return sum(v)/len(v)
    lp=local_pair_jac(60)
    lz_ls=jaccard(lab['Lz'],lab['Ls']) if 'Lz' in lab and 'Ls' in lab else 0
    mean_lab=[]
    for i in range(len(types)):
        for j in range(i+1,len(types)):
            mean_lab.append(jaccard(lab[types[i]],lab[types[j]]))
    mlab=sum(mean_lab)/len(mean_lab) if mean_lab else 0
    print(f"  средний Jaccard меж типами меток      = {mlab:.3f}")
    print(f"  Jaccard двух локальных выборок текста  = {lp:.3f}  (разные фолио, тот же размер)")
    print(f"  => если они БЛИЗКИ, различимость меток — обычная локальность, НЕ имена/смысл.")
    print(f"  => если Jaccard меток СИЛЬНО НИЖЕ локального — метки специально не-пересекаются (довод за имена).")

    print("\n=== 3. JS-дивергенция словаря меток vs бегущий текст ===")
    print("  (0 = идентичное распределение слов; большой = отдельная лексика/тема)")
    runc=collections.Counter(run)
    for t in types+['Cc']:
        if t not in lab: continue
        d=js(collections.Counter(lab[t]), runc)
        print(f"  {t:5s} JS(метки||текст) = {d:.3f}")
    # для сравнения: JS между разделами бегущего текста
    d_hr=js(collections.Counter(bysec['herbal']),collections.Counter(bysec['recipes']))
    print(f"  [сравнение] JS(herbal||recipes) = {d_hr:.3f}")

    print("\n=== 4. Репутация 'labelese': начальный глиф меток vs строк ===")
    lab_init=collections.Counter(w[0] for t in types for w in lab[t] if w)
    run_init=collections.Counter(w[0] for w in run if w)
    tl=sum(lab_init.values()); tr=sum(run_init.values())
    print(f"  {'глиф':5s} {'метки%':>8} {'текст%':>8}")
    for g,_ in lab_init.most_common(6):
        print(f"  {g:5s} {lab_init[g]/tl*100:7.1f}% {run_init.get(g,0)/tr*100:7.1f}%")

if __name__=='__main__':
    main()
