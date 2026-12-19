# -*- coding: utf-8 -*-
"""
ВИЗУАЛЬНЫЙ ЯКОРЬ, ШАГ 0-строгий: контроль ПОЗИЦИОННОГО конфаунда.
Первый прогон (visual_anchor.py) дал слабый сигнал у flower_shape (p=0.03) и root_type
(p=0.075) против ПОЛНОЙ перестановки меток. Но полная перестановка рвёт и позиционную
автокорреляцию: если визуально похожие растения стоят РЯДОМ в рукописи, а текст коррелирует
с позицией (LAAFU/само-цитирование/язык A-B/тетради), классификатор ловит ПОЗИЦИЮ, не смысл.

Три контроля:
  (1) БЛОК-НУЛЬ (циклический сдвиг последовательности меток по порядку фолио): сохраняет
      автокорреляцию меток, рвёт их привязку к тексту. Если real не бьёт этот нуль — сигнал
      был позиционным.
  (2) ПОЗИЦИЯ-БАЗЛАЙН: предсказание признака по одному только номеру фолио (k-NN по позиции).
      Если позиция предсказывает не хуже слов — слова не добавляют ничего сверх позиции.
  (3) Поправка на множественность (4 признака): порог Бонферрони p<0.0125.
"""
import re, os, sys, json, math, random, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from visual_anchor import load_folio_words, nb_cv_accuracy
random.seed(23)

BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
FEATS=os.path.join(BASE,'analysis','herbal_features.json')

def folio_num(fo):
    m=re.match(r'f(\d+)([rv])(\d*)',fo)
    if not m: return 9999
    return int(m.group(1))*2+(0 if m.group(2)=='r' else 1)

def pos_knn_accuracy(order_folios, labels, k=5):
    """k-NN по позиции (номер фолио) — leave-one-out."""
    n=len(order_folios); correct=0
    pos=[folio_num(f) for f in order_folios]
    for i in range(n):
        d=sorted(((abs(pos[i]-pos[j]),j) for j in range(n) if j!=i))[:k]
        vote=collections.Counter(labels[j] for _,j in d)
        if vote.most_common(1)[0][0]==labels[i]: correct+=1
    return correct/n

def run(feat, fw, minfreq=3, min_class=6, nperm=300):
    h=json.load(open(FEATS,encoding='utf-8'))
    items=[]
    for fo,v in h.items():
        if not v.get('is_single_plant'): continue
        val=str(v.get(feat))
        if val in ('none','none_visible','None'): continue
        if fo not in fw or len(fw[fo])<5: continue
        items.append((fo,val))
    cc=collections.Counter(v for _,v in items)
    items=[(fo,v) for fo,v in items if cc[v]>=min_class]
    # порядок по рукописи
    items.sort(key=lambda x: folio_num(x[0]))
    folios=[fo for fo,_ in items]; labels=[v for _,v in items]
    if len(set(labels))<2: return None
    dfc=collections.Counter()
    for fo in folios:
        for w in set(fw[fo]): dfc[w]+=1
    vocab=set(w for w,c in dfc.items() if minfreq<=c<=len(folios)-2)
    real=nb_cv_accuracy(folios,labels,fw,vocab,seed=1)
    # (1) блок-нуль: циклический сдвиг
    n=len(labels); block=[]
    for s in range(1,n):
        lab=labels[s:]+labels[:s]
        block.append(nb_cv_accuracy(folios,lab,fw,vocab,seed=1))
    bm=sum(block)/len(block); bsd=math.sqrt(sum((x-bm)**2 for x in block)/len(block)) or 1e-9
    zb=(real-bm)/bsd; pb=(sum(1 for x in block if x>=real)+1)/(len(block)+1)
    # (2) позиция-базлайн
    pos_acc=pos_knn_accuracy(folios,labels)
    # (3) полная перестановка (как в шаге 0) для сравнения
    perm=[]
    for p in range(nperm):
        lab=labels[:]; random.Random(7000+p).shuffle(lab)
        perm.append(nb_cv_accuracy(folios,lab,fw,vocab,seed=1))
    pm=sum(perm)/len(perm)
    dist={c:labels.count(c) for c in sorted(set(labels))}
    print(f"\n[{feat}] {len(folios)} фолио {dist}")
    print(f"  REAL(слова)={real:.3f}")
    print(f"  full-перест.нуль={pm:.3f}   БЛОК-нуль(сдвиг)={bm:.3f}±{bsd:.3f}  zблок={zb:+.1f} pблок={pb:.3f}")
    print(f"  позиция-kNN базлайн={pos_acc:.3f}  (слова добавляют сверх позиции: {'ДА' if real>pos_acc+0.02 else 'нет'})")
    strict = (pb<0.0125 and real>bm and real>pos_acc+0.02)
    print("  СТРОГИЙ ВЕРДИКТ: "+("✔ сигнал ПЕРЕЖИЛ позиционный контроль и Бонферрони"
                                 if strict else "✗ сигнал НЕ переживает контроль позиции/множественности"))
    return {'feat':feat,'real':round(real,3),'perm_null':round(pm,3),'block_null':round(bm,3),
            'z_block':round(zb,2),'p_block':round(pb,3),'pos_baseline':round(pos_acc,3),'strict':strict}

def main():
    fw=load_folio_words()
    print("ШАГ 0-строгий: контроль позиционного конфаунда (блок-нуль) + позиция-базлайн + Бонферрони p<0.0125")
    out=[]
    for feat in ['flower_shape','root_type','flower_color','leaf_shape']:
        r=run(feat,fw)
        if r: out.append(r)
    print("\n"+"="*70+"\nСВОДКА:")
    for r in out:
        print(f"  {r['feat']:14s} real={r['real']:.3f} блок-нуль={r['block_null']:.3f} "
              f"pблок={r['p_block']:.3f} позиция={r['pos_baseline']:.3f} → "
              +("СИГНАЛ" if r['strict'] else "нуль"))
    any_strict=any(r['strict'] for r in out)
    print("\nВЫВОД: "+("хотя бы один визуальный признак реально закодирован в словах — ШАГ 1 (слова-якоря) оправдан."
                        if any_strict else
                        "ни один визуальный признак не переживает контроль позиции — слабые сигналы шага 0 были\n"
                        "позиционным конфаундом (соседние фолио похожи и по картинке, и по тексту). Слов-якорей\n"
                        "'синий'/'корень' нет; раскрутка от визуального якоря невозможна."))
    json.dump(out,open(os.path.join(BASE,'analysis','visual_anchor2.json'),'w',encoding='utf-8'),
              ensure_ascii=False,indent=1)
    print("Сохранено: analysis/visual_anchor2.json")

if __name__=='__main__':
    main()
