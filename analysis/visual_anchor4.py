# -*- coding: utf-8 -*-
"""
ВЕРИФИКАЦИЯ кандидата-якоря olaiin→fibrous (и shoty→rhizome). ШАГ 1 дал held-out лифт
2.60×/1.97× против среднего блок-нуля 1.03×. Прежде чем радоваться — жёсткие проверки:

  A. Точная таблица сопряжённости + Fisher-подобный p (перестановка меток).
  B. Правильный нуль-максимум: под циклическим сдвигом меток берём МАКС лифт по всем словам
     (та же процедура «выбери лучшее слово»), строим распределение → p для реального лифта.
     Это ловит «выбор лучшего из 461 слова» (multiple testing внутри процедуры).
  C. Позиционно-секционный конфаунд: не совпадает ли olaiin просто с блоком соседних фолио
     (тогда это позиция). Смотрим, на каких фолио olaiin и как они разбросаны.
  D. Обратная проверка: если olaiin='fibrous-подобный признак', его присутствие на НЕ-гербарных
     фолио (астро/био) не должно расти — иначе это общий частотный клей.
"""
import re, os, sys, json, math, random, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from visual_anchor import load_folio_words
random.seed(41)

BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
FEATS=os.path.join(BASE,'analysis','herbal_features.json')

def folio_num(fo):
    m=re.match(r'f(\d+)([rv])',fo)
    return int(m.group(1))*2+(0 if m.group(2)=='r' else 1) if m else 9999

def load_items(feat,fw,min_class=8):
    h=json.load(open(FEATS,encoding='utf-8'))
    items=[]
    for fo,v in h.items():
        if not v.get('is_single_plant'): continue
        val=str(v.get(feat))
        if val in ('none','none_visible','None'): continue
        if fo not in fw or len(fw[fo])<5: continue
        items.append((fo,set(fw[fo]),val))
    cc=collections.Counter(v for _,_,v in items)
    return [(fo,ws,v) for fo,ws,v in items if cc[v]>=min_class], cc

def contingency(items,word,cls):
    a=sum(1 for _,ws,v in items if v==cls and word in ws)
    b=sum(1 for _,ws,v in items if v==cls and word not in ws)
    c=sum(1 for _,ws,v in items if v!=cls and word in ws)
    d=sum(1 for _,ws,v in items if v!=cls and word not in ws)
    return a,b,c,d

def lift_of(items,word,cls):
    a,b,c,d=contingency(items,word,cls)
    n=a+b+c+d
    p_cls_given_w=a/(a+c) if (a+c) else 0
    p_cls=(a+b)/n
    return p_cls_given_w/p_cls if p_cls else 0

def perm_p_word(items,word,cls,nperm=5000):
    """p: перестановка меток, лифт КОНКРЕТНОГО слова."""
    real=lift_of(items,word,cls)
    labels=[v for _,_,v in items]; wpres=[word in ws for _,ws,_ in items]
    ge=0
    for p in range(nperm):
        lab=labels[:]; random.Random(p).shuffle(lab)
        a=sum(1 for i in range(len(items)) if lab[i]==cls and wpres[i])
        ac=sum(1 for i in range(len(items)) if wpres[i])
        pc=labels.count(cls)/len(items)
        lf=(a/ac if ac else 0)/pc if pc else 0
        ge+= (lf>=real)
    return real,(ge+1)/(nperm+1)

def maxlift_null(items,cls,vocab,nshift=60):
    """Распределение МАКС-лифта (по всем словам) под циклическим сдвигом меток."""
    items=sorted(items,key=lambda x:folio_num(x[0]))
    labels=[v for _,_,v in items]
    dist=[]
    for s in range(1,min(nshift,len(labels))):
        lab=labels[s:]+labels[:s]
        sh=[(fo,ws,lab[i]) for i,(fo,ws,_) in enumerate(items)]
        best=0
        for w in vocab:
            lf=lift_of(sh,w,cls)
            a=sum(1 for _,ws,_ in sh if w in ws)
            if a>=3 and lf>best: best=lf
        dist.append(best)
    return dist

def check(feat,word,cls,fw):
    items,cc=load_items(feat,fw)
    a,b,cN,d=contingency(items,word,cls)
    print(f"\n=== {word} → {cls} ({feat}) ===")
    print(f"  таблица: {cls}&{word}={a}, {cls}&¬{word}={b}, ¬{cls}&{word}={cN}, ¬{cls}&¬{word}={d}")
    real,pw=perm_p_word(items,word,cls)
    print(f"  лифт={real:.2f}×, p(перест. этого слова)={pw:.4f}")
    dfc=collections.Counter()
    for _,ws,_ in items:
        for w in ws: dfc[w]+=1
    vocab=set(w for w,c in dfc.items() if 3<=c<=len(items)-3)
    nd=maxlift_null(items,cls,vocab)
    nm=sum(nd)/len(nd); nge=sum(1 for x in nd if x>=real)
    print(f"  МАКС-лифт-нуль (выбор лучшего из |V|={len(vocab)} под сдвигом): среднее={nm:.2f}×, "
          f"max={max(nd):.2f}×, доля ≥ real={ (nge+1)/(len(nd)+1):.3f}")
    # фолио, где стоит слово, и класс
    fol=[(fo,v) for fo,ws,v in items if word in ws]
    poss=sorted(folio_num(fo) for fo,_ in fol)
    print(f"  фолио с {word}: {len(fol)} шт, из них {cls}: {sum(1 for _,v in fol if v==cls)}. "
          f"позиции(f-номер×2): {poss}")
    survive = pw<0.01 and (nge+1)/(len(nd)+1) < 0.1
    print("  → "+("ПЕРЕЖИЛ обе проверки — настоящий кандидат-якорь"
                  if survive else "НЕ переживает нуль-максимум (артефакт выбора лучшего слова)"))
    return survive

def frequency_context(word,fw):
    """D: растёт ли слово на не-гербарных секциях (тогда это общий клей)."""
    def sec(fo):
        m=re.match(r'f(\d+)',fo); n=int(m.group(1)) if m else 0
        return 'herbal' if n<=66 else 'other'
    per=collections.Counter(); folcnt=collections.Counter()
    for fo,ws in fw.items():
        s=sec(fo); folcnt[s]+=1
        if word in ws: per[s]+=1
    print(f"\n  [{word}] присутствие по секциям: "
          +", ".join(f"{s}: {per[s]}/{folcnt[s]} фолио ({per[s]/folcnt[s]:.0%})" for s in folcnt))

def main():
    fw=load_folio_words()
    print("ВЕРИФИКАЦИЯ кандидатов-якорей строгим нуль-максимумом (контроль выбора лучшего слова)")
    s1=check('root_type','olaiin','fibrous',fw); frequency_context('olaiin',fw)
    s2=check('root_type','shoty','rhizome_segmented',fw); frequency_context('shoty',fw)
    print("\n"+"="*70)
    print(f"ИТОГ: olaiin→fibrous {'ВЫЖИЛ' if s1 else 'артефакт'}; shoty→rhizome {'ВЫЖИЛ' if s2 else 'артефакт'}")
    if not (s1 or s2):
        print("Оба кандидата — артефакт процедуры «выбери лучшее из сотен слов»: под нуль-максимумом\n"
              "такие лифты возникают случайно. Устойчивого визуального слова-якоря нет.")

if __name__=='__main__':
    main()
