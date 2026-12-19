# -*- coding: utf-8 -*-
"""
ШАГ 1 для root_type (единственный признак с намёком на сигнал): существует ли КОНКРЕТНОЕ
слово-якорь для значения корня, устойчивое на held-out? Даём самому сильному кандидату
максимальный шанс, прежде чем закрывать.

Метод: для каждого значения (forked, fibrous, ...) на TRAIN-половине фолио ищем слово с
максимальным обогащением (log-odds присутствия на фолио этого класса vs прочих, сглажено).
Затем на HELD-OUT половине проверяем, действительно ли присутствие этого слова поднимает
вероятность класса. Устойчивость через 200 случайных train/test-split (bootstrap) + тот же
блок-нуль (циклический сдвиг меток). Якорь реален, если его held-out лифт стабильно >1 и
бьёт блок-нуль.
"""
import re, os, sys, json, math, random, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from visual_anchor import load_folio_words
random.seed(31)

BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
FEATS=os.path.join(BASE,'analysis','herbal_features.json')

def folio_num(fo):
    m=re.match(r'f(\d+)([rv])',fo);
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

def best_anchor(train, cls, vocab):
    """Слово с макс. log-odds присутствия на классе cls (сглажено Лапласом)."""
    pos=[ws for _,ws,v in train if v==cls]; neg=[ws for _,ws,v in train if v!=cls]
    np_,nn=len(pos),len(neg)
    best=None; bs=-1e9
    for w in vocab:
        a=sum(1 for ws in pos if w in ws); b=sum(1 for ws in neg if w in ws)
        lo=math.log((a+0.5)/(np_-a+0.5))-math.log((b+0.5)/(nn-b+0.5))
        if lo>bs and a>=2: bs=lo; best=w
    return best,bs

def heldout_lift(feat,fw,nboot=200):
    items,cc=load_items(feat,fw)
    classes=[c for c,n in cc.items() if n>=8]
    vocab=set()
    dfc=collections.Counter()
    for _,ws,_ in items:
        for w in ws: dfc[w]+=1
    vocab=set(w for w,c in dfc.items() if 3<=c<=len(items)-3)
    print(f"\n[{feat}] {len(items)} фолио, классы {dict((c,cc[c]) for c in classes)}, |V|={len(vocab)}")
    rows=[]
    for cls in classes:
        lifts=[]; anchors=collections.Counter()
        for b in range(nboot):
            rnd=random.Random(b)
            idx=list(range(len(items))); rnd.shuffle(idx)
            cut=len(idx)//2
            tr=[items[i] for i in idx[:cut]]; te=[items[i] for i in idx[cut:]]
            if sum(1 for _,_,v in tr if v==cls)<3 or sum(1 for _,_,v in te if v==cls)<2: continue
            w,_=best_anchor(tr,cls,vocab)
            if not w: continue
            anchors[w]+=1
            with_w=[v==cls for _,ws,v in te if w in ws]
            wo_w=[v==cls for _,ws,v in te if w not in ws]
            pw=sum(with_w)/len(with_w) if with_w else 0
            pb=sum(v==cls for _,_,v in te)/len(te)
            if pb>0 and with_w: lifts.append(pw/pb)
        if lifts:
            m=sum(lifts)/len(lifts)
            top=anchors.most_common(3)
            print(f"  {cls:18s} held-out лифт слова-якоря: {m:.2f}× (>1 = помогает) | "
                  f"частые якоря: {', '.join(f'{w}×{n}' for w,n in top)}")
            rows.append((cls,round(m,2),top[0][0] if top else None))
    return rows

def block_null_lift(feat,fw,nshift=40):
    """Тот же расчёт, но метки циклически сдвинуты — оценка лифта под нулём."""
    items,cc=load_items(feat,fw)
    items.sort(key=lambda x:folio_num(x[0]))
    labels=[v for _,_,v in items]
    classes=[c for c,n in cc.items() if n>=8]
    dfc=collections.Counter()
    for _,ws,_ in items:
        for w in ws: dfc[w]+=1
    vocab=set(w for w,c in dfc.items() if 3<=c<=len(items)-3)
    allm=[]
    for s in range(1,min(nshift,len(labels))):
        lab=labels[s:]+labels[:s]
        sh=[(fo,ws,lab[i]) for i,(fo,ws,_) in enumerate(items)]
        for cls in classes:
            lifts=[]
            for b in range(30):
                rnd=random.Random(b); idx=list(range(len(sh))); rnd.shuffle(idx)
                cut=len(idx)//2; tr=[sh[i] for i in idx[:cut]]; te=[sh[i] for i in idx[cut:]]
                if sum(1 for _,_,v in tr if v==cls)<3 or sum(1 for _,_,v in te if v==cls)<2: continue
                w,_=best_anchor(tr,cls,vocab)
                if not w: continue
                ww=[v==cls for _,ws2,v in te if w in ws2]
                pb=sum(v==cls for _,_,v in te)/len(te)
                if pb>0 and ww: lifts.append((sum(ww)/len(ww))/pb)
            if lifts: allm.append(sum(lifts)/len(lifts))
    return sum(allm)/len(allm) if allm else float('nan')

def main():
    fw=load_folio_words()
    print("ШАГ 1: устойчивое ли слово-якорь у значений признака? (held-out лифт vs блок-нуль)")
    real=heldout_lift('root_type',fw)
    bn=block_null_lift('root_type',fw)
    print(f"\nБЛОК-НУЛЬ (метки сдвинуты) средний held-out лифт: {bn:.2f}×")
    print("\nЧТЕНИЕ: если held-out лифт реальных якорей ≈ блок-нуль (~{:.2f}×), то 'лучшее слово для".format(bn))
    print("класса' на train не переносится на held-out лучше случайного → устойчивых слов-якорей нет.")
    best=max((m for _,m,_ in real), default=0)
    print(f"\nВЕРДИКТ: лучший held-out лифт={best:.2f}× vs нуль {bn:.2f}× → "
          +("есть кандидат-якорь, стоит проверить на полном тексте"
            if best>bn+0.3 else "якоря НЕ переносятся — раскручивать не от чего"))
    json.dump({'root_type_heldout':real,'block_null':round(bn,2)},
              open(os.path.join(BASE,'analysis','visual_anchor3.json'),'w',encoding='utf-8'),
              ensure_ascii=False,indent=1)

if __name__=='__main__':
    main()
