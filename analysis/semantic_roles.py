# -*- coding: utf-8 -*-
"""
ИГРА В ПРЕДПОЛОЖЕНИЯ — но дисциплинированная (запрос пользователя).

Нельзя верифицировать «код→значение» без ключа (реестр, этапы 5/8/10/14). НО можно
назначить смысловые РОЛИ по распределительной подписи и выдать ПРОВЕРЯЕМЫЕ под-предсказания.
Каждый класс имеет подпись; совпадение с ней делает догадку обоснованной, а не случайной.

Классы и их подписи:
  ЦВЕТА/КАЧЕСТВА — закрытый класс МОДИФИКАТОРОВ, ИНВАРИАНТНЫХ к разделу (красным бывает
     цветок, жидкость, звезда) => высокая секционная энтропия + примыкание к разным сущ.
  ЧАСТИ РАСТЕНИЙ (корень/лист/цветок/семя) — метки/зачины в ГЕРБАРИИ, ПОВТОРЯЮТСЯ на многих
     листах (у каждого растения есть эти части) и СО-ВСТРЕЧАЮТСЯ на одной странице (паради́гма).
  НЕБЕСНЫЕ/ЗВЁЗДЫ — astro/cosmo, кольцевые метки; имена звёзд = открытый набор.
  МЕРЫ/КОЛИЧЕСТВА — recipes/pharma, закрытый повторяющийся набор, часто зачин строки.
  ТЕЛА/БАЛНЕО — bio, метки фигур.

Falsifiable-предсказания:
  P1 «части растений» должны СО-ВСТРЕЧАТЬСЯ на одних листах чаще случайного (paradigm-test).
  P2 «цвета» должны примыкать к сущ. из РАЗНЫХ кластеров (модифицируют что угодно).
Всё помечено как СПЕКУЛЯЦИЯ. Никаких конкретных «chol=красный» — это была бы фабрикация.
"""
import re, os, sys, json, math, random, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
random.seed(41)

BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=BASE+r"\analysis\corpus.json"
KUZ=BASE+r"\analysis\kuzdra.json"
ADJ=BASE+r"\analysis\adj_fields.json"
FLD=BASE+r"\analysis\field_dictionary.json"

def sec(folio):
    m=re.match(r'f(\d+)',folio); n=int(m.group(1)) if m else 0
    if n<=66: return 'herbal'
    if n<=73: return 'astro'
    if n<=84: return 'bio'
    if n<=86: return 'cosmo'
    if n<=102: return 'pharma'
    return 'recipes'
SECTS=['herbal','astro','bio','cosmo','pharma','recipes']

def load():
    d=json.load(open(CORPUS,encoding='utf-8'))
    lines=[]
    for ln in d['lines']:
        ws=[w for w in ln['words'] if '?' not in w and '*' not in w]
        if ws: lines.append((ln['folio'],ln['line'],ws))
    return lines

def main():
    lines=load()
    K=json.load(open(KUZ,encoding='utf-8'))
    clusters=K['classes']; assign=K['clusters']
    adjd=json.load(open(ADJ,encoding='utf-8'))
    adjlike={x['w'] for x in adjd['adj_like']}
    field=json.load(open(FLD,encoding='utf-8'))

    # базовая статистика по словам
    freq=collections.Counter(); wsec=collections.defaultdict(collections.Counter)
    wfol=collections.defaultdict(set); wline0=collections.Counter()
    rn=collections.defaultdict(collections.Counter); ln_=collections.defaultdict(collections.Counter)
    for fo,li,ws in lines:
        for i,w in enumerate(ws):
            freq[w]+=1; wsec[w][sec(fo)]+=1; wfol[w].add(fo)
            if i==0: wline0[w]+=1
            if i<len(ws)-1: rn[w][ws[i+1]]+=1
            if i>0: ln_[w][ws[i-1]]+=1
    def sec_entropy(w):
        c=wsec[w]; n=sum(c.values())
        if not n: return 0
        return -sum((v/n)*math.log2(v/n) for v in c.values())/math.log2(len(SECTS))

    # ---------- КАНДИДАТЫ В ЦВЕТА/КАЧЕСТВА ----------
    # модификатор + высокая секционная энтропия + разнообразие модифицируемых сущ.
    nounset=set(assign)
    def headdiv(w):
        heads=set()
        for nb in list(rn[w])+list(ln_[w]):
            if nb in nounset: heads.add(assign[nb])
        return len(heads)
    colcand=[]
    for w in adjlike:
        if freq[w]<12: continue
        se=sec_entropy(w); hd=headdiv(w)
        colcand.append((se*0.6+min(hd,6)/6*0.4, w, se, hd, freq[w]))
    colcand.sort(reverse=True)
    print("СПЕКУЛЯЦИЯ 1 — КАНДИДАТЫ В «ЦВЕТА/КАЧЕСТВА»")
    print("(модификаторы, инвариантные к разделу, цепляющиеся к разным кластерам сущ.):")
    print(f"  {'слово':9s} sec-энтроп. кластеров-хозяев freq")
    for sc,w,se,hd,fr in colcand[:10]:
        print(f"  {w:9s}   {se:.2f}        {hd:2d}          {fr}")
    color_set=[w for _,w,_,_,_ in colcand[:8]]
    # P2: цвета модифицируют РАЗНЫЕ кластеры — но НУЛЬ: случайные слова той же частоты тоже?
    def head_breadth(words):
        h=set()
        for w in words:
            for nb in list(rn[w])+list(ln_[w]):
                if nb in nounset: h.add(assign[nb])
        return len(h)
    obs_b=head_breadth(color_set)
    pool_c=[w for w in freq if 25<=freq[w]<=80]
    nb=[head_breadth(random.sample(pool_c,8)) for _ in range(300)]
    mub=sum(nb)/len(nb); sdb=math.sqrt(sum((x-mub)**2 for x in nb)/len(nb)) or 1e-9
    print(f"  P2-тест: топ-8 цепляются к {obs_b}/12 кластерам | СЛУЧАЙНЫЕ той же частоты {mub:.1f}/12 "
          f"z={(obs_b-mub)/sdb:+.1f} ({'шире случайного ✓' if (obs_b-mub)/sdb>2 else 'НЕ отличимо от случайного ✗'})")

    # ---------- КАНДИДАТЫ В ЧАСТИ РАСТЕНИЙ ----------
    # гербарий-доминантные, повторяются на многих ЛИСТАХ, часто зачин/метка
    herb_fol=set(fo for fo,_,_ in lines if sec(fo)=='herbal')
    nH=len(herb_fol)
    # КЛЮЧ: контроль частоты. Ожидаемое число разных листов при N вхождениях (случайно) =
    # nH*(1-(1-1/nH)^N). Остаток obs-exp>0 => слово РАВНОМЕРНО разбросано (роль, а не тема).
    # И только КОНТЕНТНЫЙ класс (служебные daiin/chol/y исключаем — это «the/of»).
    def is_content(w): return w in clusters and clusters[w]['class'] in ('NOUN','VERB')
    partcand=[]
    for w in freq:
        if freq[w]<10 or not is_content(w): continue
        hf=len([f for f in wfol[w] if sec(f)=='herbal'])
        if wsec[w]['herbal']/max(1,sum(wsec[w].values()))<0.4: continue
        N=wsec[w]['herbal']
        exp=nH*(1-(1-1/nH)**N)
        resid=hf-exp
        init=wline0[w]/freq[w]
        partcand.append((resid, w, hf, exp, init, freq[w]))
    partcand.sort(reverse=True)
    print("\nСПЕКУЛЯЦИЯ 2 — КАНДИДАТЫ В «ЧАСТИ РАСТЕНИЙ» (контентные, частота-контролируемые)")
    print(f"(гербарий-доминантные; остаток = листов сверх ожидаемого-по-частоте, из {nH}):")
    print(f"  {'слово':9s} листов ожид. остаток зачин freq")
    part_set=[w for _,w,_,_,_,_ in partcand[:10]]
    for resid,w,hf,exp,init,fr in partcand[:10]:
        print(f"  {w:9s}   {hf:3d}  {exp:5.1f}  {resid:+5.1f}  {100*init:4.0f}%  {fr}")
    # P1 paradigm-test: со-встречаемость кандидатов на одних листах > случайного?
    def cooc(words):
        folmap=collections.defaultdict(set)
        for fo,_,ws in lines:
            for w in ws:
                if w in words: folmap[fo].add(w)
        pairs=0; both=0
        ws=list(words)
        folsets={fo:s for fo,s in folmap.items()}
        obs=sum(1 for fo,s in folsets.items() if len(s)>=2)
        return obs, len([f for f in herb_fol])
    obs,tot=cooc(set(part_set))
    # нуль: случайные слова той же частоты
    pool=[w for w in freq if 10<=freq[w]<=max(freq[x] for x in part_set)]
    nulls=[]
    for _ in range(300):
        rs=set(random.sample(pool,len(part_set)))
        o,_=cooc(rs); nulls.append(o)
    mu=sum(nulls)/len(nulls); sd=math.sqrt(sum((x-mu)**2 for x in nulls)/len(nulls)) or 1e-9
    print(f"  P1 paradigm-test (со-встреча ≥2 кандидатов на листе): {obs} листов vs "
          f"случайно {mu:.1f} z={(obs-mu)/sd:+.1f} "
          f"({'со-встречаются как части одного растения ✓' if (obs-mu)/sd>2 else 'не парадигма ✗'})")

    # ---------- РОЛИ КЛАСТЕРОВ (сводная угадайка) ----------
    print("\nСПЕКУЛЯТИВНЫЕ РОЛИ КЛАСТЕРОВ (по полю размещения — уровень СФЕРЫ, не слова):")
    ci_sec=collections.defaultdict(collections.Counter); ci_fol=collections.defaultdict(set)
    ci_mem=collections.defaultdict(list)
    for w,ci in assign.items():
        ci_mem[ci].append(w)
        for f in wfol[w]:
            ci_sec[ci][sec(f)]+=1; ci_fol[ci].add(f)
    fld=json.load(open(FLD,encoding='utf-8'))
    def guess_role(ci):
        s=ci_sec[ci]; n=sum(s.values()); top=s.most_common(1)[0][0]
        spread=len(ci_fol[ci])
        # эвристика ролей
        if top=='herbal' and spread>25: return "части/признаки растений (широко по гербарию)"
        if top=='herbal': return "гербарий-специфичные (виды/свойства)"
        if top in('astro','cosmo'): return "небесные/календарные (кольца, зодиак)"
        if top=='bio': return "телесные/бальнео (подписи фигур)"
        if top=='pharma': return "фарма-объекты (сосуды/составы)"
        return "рецептурные/процедурные"
    for ci in sorted(ci_mem):
        role=guess_role(ci)
        print(f"  С{ci:2d} ({len(ci_mem[ci]):2d} слов, {len(ci_fol[ci])} листов): {role}")
        print(f"       примеры: {', '.join(ci_mem[ci][:8])}")

    print("\n" + "="*70)
    print("ЧЕСТНАЯ РАМКА: это СПЕКУЛЯЦИЯ уровня СФЕРЫ (класс объекта), не перевод слов.")
    print("Обоснованность = совпадение с распределительной подписью + P1/P2-тесты выше.")
    print("Конкретные значения (chol=красный и т.п.) НЕ выдаём — они нефальсифицируемы (этап 10).")

    out={'color_candidates':[{'w':w,'sec_entropy':round(se,3),'host_clusters':hd,'freq':fr}
                             for _,w,se,hd,fr in colcand[:12]],
         'plantpart_candidates':[{'w':w,'herbal_folios':hf,'residual':round(resid,2),'freq':fr}
                                 for resid,w,hf,exp,init,fr in partcand[:12]],
         'color_P2_z':round((obs_b-mub)/sdb,2),
         'paradigm_z':round((obs-mu)/sd,2),
         'cluster_roles':{str(ci):guess_role(ci) for ci in ci_mem}}
    json.dump(out,open(BASE+r"\analysis\semantic_roles.json",'w',encoding='utf-8'),
              ensure_ascii=False,indent=1)
    print("\nСохранено: analysis/semantic_roles.json")

if __name__=='__main__':
    main()
