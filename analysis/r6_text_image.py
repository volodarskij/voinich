# -*- coding: utf-8 -*-
"""
R6 (внешний якорь = морфология растений с изображений): кодирует ли ТЕКСТ листа то,
что НАРИСОВАНО? Генератор само-цитирования этого знать не может по построению.
Тест: делят ли листы с ОДИНАКОВЫМ визуальным признаком (форма листа/корня/цветка)
больше КОНТЕНТНОГО словаря, чем листы с разными? Сравнение с перестановочным нулём
(перемешать признаки по листам). z>3 => текст кодирует образ => СМЫСЛ.
"""
import json, collections, random, statistics, itertools
random.seed(0)
FEAT=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\herbal_features.json"
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"
def load():
    feats=json.load(open(FEAT,encoding='utf-8'))
    d=json.load(open(CORPUS,encoding='utf-8'))
    fw=collections.defaultdict(collections.Counter)
    for ln in d['lines']:
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            fw[ln['folio']][w]+=1
    return feats, fw
def main():
    feats, fw=load()
    folios=[f for f in feats if f in fw and feats[f].get('is_single_plant')]
    print(f"Листов с одним растением и текстом: {len(folios)}")
    # контентные слова: df<=8 по этим листам (не служебные)
    df=collections.Counter()
    for f in folios:
        for w in set(fw[f]): df[w]+=1
    def content(f): return set(w for w in fw[f] if 2<=df[w]<=8)
    cont={f:content(f) for f in folios}
    def jac(a,b):
        u=len(cont[a]|cont[b]); return len(cont[a]&cont[b])/u if u else 0
    def within_between(assign):
        # assign: folio->value; средний Jaccard внутри групп vs между
        groups=collections.defaultdict(list)
        for f in assign: groups[assign[f]].append(f)
        wi=[];
        for v,fs in groups.items():
            for a,b in itertools.combinations(fs,2): wi.append(jac(a,b))
        return statistics.mean(wi) if wi else 0
    for feature in ['leaf_shape','root_type','flower_shape','flower_color']:
        assign={f:feats[f].get(feature) for f in folios}
        # исключим 'none'/None
        valid=[f for f in folios if assign[f] and assign[f]!='none' and assign[f]!='none_visible']
        vals=collections.Counter(assign[f] for f in valid)
        real=within_between({f:assign[f] for f in valid})
        # нуль: перемешать значения признака по valid-листам
        nulls=[]
        vlist=[assign[f] for f in valid]
        for _ in range(300):
            random.shuffle(vlist)
            nulls.append(within_between({f:vlist[i] for i,f in enumerate(valid)}))
        nm=statistics.mean(nulls); ns=statistics.pstdev(nulls) or 1e-9
        z=(real-nm)/ns
        print(f"  {feature:13s} ({len(valid)} листов, {len(vals)} значений): "
              f"внутри-групп Jaccard {real:.4f} vs нуль {nm:.4f} | z={z:+.2f}"
              f"  {'<<< СМЫСЛ: текст кодирует образ!' if z>3 else ''}")
    print("\nz>3 => листы с одинаковым НАРИСОВАННЫМ признаком делят больше слов => текст↔образ.")

if __name__=='__main__':
    main()
