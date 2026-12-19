# -*- coding: utf-8 -*-
"""
ТЕСТ КРИТИКА: фарма-раздел (f88-102) — ЧИСТЫЙ канал образ↔метка (короткие подписи у
изолированных ЧАСТЕЙ растений). Признак — не морфология, а depicted PART (корень/лист/
цветок/семя). Ищем МЕТКУ-слово, обогащённое на фолио с данной доминирующей частью.
Оценка: перестановочный нуль + эффект-сайз (не только Бонферрони — по совету критика,
т.к. гомофония даёт низкую precision даже при реальном сигнале).
Вход: pharma_features.json (агент) + labels.json (метки по фолио).
"""
import os, sys, json, collections, random, re
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2025)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
FEAT=os.path.join(BASE,"analysis","pharma_features.json")
LABELS=os.path.join(BASE,"analysis","labels.json")

def fnum(f):
    m=re.match(r'f(\d+)',f); return int(m.group(1)) if m else 0

def load_labels_by_folio():
    d=json.load(open(LABELS,encoding='utf-8'))
    by=collections.defaultdict(list)
    for typ,items in d.items():
        for it in items:
            if 88<=fnum(it['folio'])<=102 and '?' not in it['w']:
                by[it['folio']].append(it['w'])
    return by

def enrichment(group, wf, allf):
    G=set(group); O=set(allf)-G; nG=len(G); nO=len(O)
    cand=[]
    for w,fols in wf.items():
        inG=len(fols&G); inO=len(fols&O)
        if inG<2: continue
        score=inG/nG-(inO/nO if nO else 0)
        cand.append((score,inG,inO,w))
    cand.sort(reverse=True)
    return cand
def best(group,wf,allf):
    c=enrichment(group,wf,allf); return c[0][0] if c else 0

def main():
    if not os.path.exists(FEAT):
        print("НЕТ pharma_features.json — жду классификацию агента."); return
    feats=json.load(open(FEAT,encoding='utf-8'))
    labs=load_labels_by_folio()
    # сопоставить фолио классификации с фолио меток (метки бывают с суффиксами r1/r2)
    def base_folio(f): return re.match(r'(f\d+[rv])',f).group(1) if re.match(r'(f\d+[rv])',f) else f
    # агрегируем метки на уровень фолио-стороны
    lab_by=collections.defaultdict(list)
    for f,ws in labs.items(): lab_by[base_folio(f)] += ws
    folios=[f for f in feats if lab_by.get(base_folio(f)) and feats[f].get('dominant_part')]
    # word -> set(base_folio) в фарме
    wf=collections.defaultdict(set)
    allf=set(base_folio(f) for f in folios)
    for f in folios:
        bf=base_folio(f)
        for w in set(lab_by[bf]): wf[w].add(bf)
    print(f"Фарма-фолио классифицировано: {len(folios)} | с метками: {len(allf)}")
    parts=collections.Counter(feats[f]['dominant_part'] for f in folios)
    print("Доминирующие части:", dict(parts),"\n")

    groups=collections.defaultdict(set)
    for f in folios:
        groups[feats[f]['dominant_part']].add(base_folio(f))
    NT=0; hits=[]
    for val,fols in sorted(groups.items(),key=lambda x:-len(x[1])):
        fols=list(fols)
        if len(fols)<3: continue
        NT+=1
        cand=enrichment(fols,wf,allf)
        if not cand: continue
        real=cand[0][0]
        null=[best(random.sample(list(allf),len(fols)),wf,allf) for _ in range(500)]
        p=sum(1 for x in null if x>=real)/len(null)
        print(f"«{val}» ({len(fols)} фолио): лучший скор={real:.3f}, p={p:.3f}"+("  <== значимо" if p<0.05 else ""))
        print(f"   кандидаты-метки: "+", ".join(f"{w}[{inG}/{inG+inO}ф]" for _,inG,inO,w in cand[:6]))
        if p<0.05: hits.append((val,cand[0][3],real,p))
    print(f"\nТестов: {NT}, Бонферрони p<{0.05/max(NT,1):.4f}")
    print("Значимые (p<0.05):", hits if hits else "нет")
    print("\nЧТЕНИЕ: метка, обогащённая у фолио с одной частью растения (напр. 'корень') →")
    print("кандидат в значение части. Чистый канал фарма — последний шанс на якорь изнутри.")

if __name__=='__main__':
    main()
