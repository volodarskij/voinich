# -*- coding: utf-8 -*-
"""
ВИЗУАЛЬНЫЙ ЯКОРЬ (запрос пользователя): якорить слова через визуальные признаки растений.
Идея: все развороты с корнем определённого типа / все с синими цветками должны делить
слово(а), кодирующее(ие) этот признак. Если так — из якоря можно раскручивать текст.

СТРОГИЙ ПОРЯДОК ПРОВЕРКИ (иначе — самообман этапа 10):
  ШАГ 0 (make-or-break): закодирована ли визуальная категория в словах страницы ВООБЩЕ?
    Обучаем классификатор (Naive Bayes по присутствию слов) на train-фолио, предсказываем
    признак held-out фолио. Сравниваем точность с ПЕРЕСТАНОВОЧНЫМ нулём (метки перемешаны).
    real ≈ null → визуальной инфо в тексте нет → якорей быть не может, раскрутка бессмысленна.
    real >> null → сигнал есть → переходим к ШАГУ 1.
  ШАГ 1: конкретные слова-якоря для значения признака (обогащение + held-out устойчивость).

Признаки берём из herbal_features.json (112 фолио, ручная разметка сканов).
Слова — из corpus.json, только гербарные фолио.
"""
import re, os, sys, json, math, random, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
random.seed(23)

BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,'analysis','corpus.json')
FEATS=os.path.join(BASE,'analysis','herbal_features.json')

def load_folio_words():
    d=json.load(open(CORPUS,encoding='utf-8'))
    fw=collections.defaultdict(list)
    for ln in d['lines']:
        ws=[w for w in ln['words'] if '?' not in w and '*' not in w]
        fw[ln['folio']].extend(ws)
    return fw

def nb_cv_accuracy(folios, labels, folio_words, vocab, nfolds=8, seed=0):
    """Leave-fold-out Naive-Bayes (Бернулли по присутствию слова). Возвращает точность и
    базу (доля мажоритарного класса) — на ЭТОМ распределении меток."""
    rnd=random.Random(seed)
    idx=list(range(len(folios))); rnd.shuffle(idx)
    folds=[idx[i::nfolds] for i in range(nfolds)]
    V=list(vocab); Vi={w:i for i,w in enumerate(V)}
    classes=sorted(set(labels))
    correct=0; total=0
    for f in folds:
        test=set(f); train=[i for i in idx if i not in test]
        if not train or not f: continue
        # априор + условные P(word|class) со сглаживанием Лапласа
        cls_docs=collections.defaultdict(list)
        for i in train: cls_docs[labels[i]].append(i)
        logprior={}; wpres={}
        present={i:set(folio_words[folios[i]]) & vocab for i in train+list(test)}
        for c in classes:
            docs=cls_docs.get(c,[])
            logprior[c]=math.log((len(docs)+1)/(len(train)+len(classes)))
            cnt=collections.Counter()
            for i in docs:
                for w in present[i]: cnt[w]+=1
            nd=len(docs)
            wpres[c]=[ (math.log((cnt.get(w,0)+1)/(nd+2)),
                        math.log((nd-cnt.get(w,0)+1)/(nd+2))) for w in V ]
        for i in test:
            pw=present[i]
            best=None; bs=-1e18
            for c in classes:
                s=logprior[c]
                wp=wpres[c]
                for j,w in enumerate(V):
                    s+= wp[j][0] if w in pw else wp[j][1]
                if s>bs: bs=s; best=c
            correct+= (best==labels[i]); total+=1
    return correct/total if total else 0

def run_feature(feat, folio_words, minfreq=3, min_class=6, nperm=200):
    h=json.load(open(FEATS,encoding='utf-8'))
    # только одиночные растения с заданным значением признака и непустым текстом
    items=[]
    for fo,v in h.items():
        if not v.get('is_single_plant'): continue
        val=str(v.get(feat))
        if val in ('none','none_visible','None'): continue
        if fo not in folio_words or len(folio_words[fo])<5: continue
        items.append((fo,val))
    # оставить только классы с >=min_class фолио
    cc=collections.Counter(v for _,v in items)
    items=[(fo,v) for fo,v in items if cc[v]>=min_class]
    if len(set(v for _,v in items))<2:
        print(f"  [{feat}] <2 классов с >= {min_class} фолио — пропуск"); return
    folios=[fo for fo,_ in items]; labels=[v for _,v in items]
    # словарь: слова, встречающиеся на >=minfreq РАЗНЫХ фолио выборки
    dfc=collections.Counter()
    for fo in folios:
        for w in set(folio_words[fo]): dfc[w]+=1
    vocab=set(w for w,c in dfc.items() if c>=minfreq and c<=len(folios)-2)
    base=cc.most_common(1)[0][1]/len(items)
    real=nb_cv_accuracy(folios,labels,folio_words,vocab,seed=1)
    # перестановочный нуль: перемешать метки
    perms=[]
    for p in range(nperm):
        lab=labels[:]; random.Random(1000+p).shuffle(lab)
        perms.append(nb_cv_accuracy(folios,lab,folio_words,vocab,seed=1))
    pm=sum(perms)/len(perms); psd=math.sqrt(sum((x-pm)**2 for x in perms)/len(perms)) or 1e-9
    z=(real-pm)/psd
    pval=(sum(1 for x in perms if x>=real)+1)/(len(perms)+1)
    classes=sorted(set(labels))
    dist={c:labels.count(c) for c in classes}
    print(f"\n[{feat}] {len(folios)} фолио, классы {dist}")
    print(f"  |V|={len(vocab)}, база(мажор.)={base:.2f}")
    print(f"  held-out точность NB: REAL={real:.3f}  NULL(перест.)={pm:.3f}±{psd:.3f}  z={z:+.1f}  p={pval:.3f}")
    verdict = (pval<0.05 and real>pm)
    print("  ВЕРДИКТ: "+("✔ визуальный признак ПРЕДСКАЗУЕМ из слов страницы (сигнал есть, к ШАГУ 1)"
                          if verdict else "✗ слова страницы НЕ несут этот визуальный признак"))
    return {'feat':feat,'nfolios':len(folios),'classes':dist,'vocab':len(vocab),
            'base':round(base,3),'real':round(real,3),'null':round(pm,3),
            'z':round(z,2),'p':round(pval,3),'signal':verdict}

def main():
    fw=load_folio_words()
    print("ШАГ 0 — закодирована ли визуальная категория в словах страницы? (NB held-out vs перестановочный нуль)")
    out=[]
    for feat in ['flower_color','root_type','leaf_shape','flower_shape']:
        r=run_feature(feat,fw)
        if r: out.append(r)
    any_signal=any(r['signal'] for r in out)
    print("\n"+"="*70)
    print("СВОДКА ШАГА 0:")
    for r in out:
        print(f"  {r['feat']:14s} real={r['real']:.3f} null={r['null']:.3f} z={r['z']:+.1f} p={r['p']:.3f} "
              +("СИГНАЛ" if r['signal'] else "нуль"))
    print("\nЕсли НИ ОДИН признак не предсказуем — визуальной информации в тексте нет,")
    print("значит слов-якорей 'синий'/'корень' не существует, и раскрутка от них невозможна.")
    print("Если ХОТЬ ОДИН предсказуем — переходим к извлечению конкретных слов-якорей (ШАГ 1).")
    json.dump({'step0':out,'any_signal':any_signal},
              open(os.path.join(BASE,'analysis','visual_anchor.json'),'w',encoding='utf-8'),
              ensure_ascii=False,indent=1)
    print("\nСохранено: analysis/visual_anchor.json")

if __name__=='__main__':
    main()
