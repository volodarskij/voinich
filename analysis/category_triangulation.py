# -*- coding: utf-8 -*-
"""
ТРИАНГУЛЯЦИЯ КАТЕГОРИАЛЬНЫМИ КРУГАМИ (запрос пользователя): характеризовать слово ПЕРЕСЕЧЕНИЕМ
многих слабых «кругов» второго порядка — не «кто мой сосед» (идентичность, само-цитирование
делает её 95% шумом, этап «судоку»), а «к каким КЛАССАМ принадлежат мои соседи»:
со-встречается с кластером C_k? стоит в разделе S? какого куздра-класса? Гипотеза: где кругов
пересекается много, смысловая ячейка сужается к уникальной, и один внешний якорь раскрутит текст.

Что проверяем строго (иначе — самообман):
  Q1 РАЗРЕШАЮЩАЯ СИЛА: предсказывают ли КАТЕГОРИИ соседей собственный кластер слова (held-out)?
     Если да и выше graphwalk-нуля — категориальные круги несут структуру сверх генерации.
  Q2 РАЗМЕР ЯЧЕЙКИ: сколько слов имеют ПОЧТИ ТОТ ЖЕ полный отпечаток (класс ∩ раздел ∩
     категориальный профиль)? Ячейки-синглтоны → триангуляция сходится; крупные → члены
     взаимозаменяемы (один якорь не различает их). Real vs graphwalk-нуль.
  Q3 РЫЧАГ РАСПРОСТРАНЕНИЯ: якорим 1 слово — сколько соседей ПО ОТПЕЧАТКУ становятся
     уникально определены (ячейка=1), сколько остаются в облаке неоднозначности.
"""
import re, os, sys, json, math, random, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
random.seed(53)

BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,'analysis','corpus.json')
KU=os.path.join(BASE,'analysis','kuzdra.json')

def sec(folio):
    m=re.match(r'f(\d+)',folio); n=int(m.group(1)) if m else 0
    if n<=66: return 'herbal'
    if n<=73: return 'astro'
    if n<=84: return 'bio'
    if n<=86: return 'cosmo'
    if n<=102: return 'pharma'
    return 'recipes'

def load_lines(stream_source='real'):
    d=json.load(open(CORPUS,encoding='utf-8'))
    lines=[]
    for ln in d['lines']:
        ws=[w for w in ln['words'] if '?' not in w and '*' not in w]
        if ws: lines.append((ln['folio'],ws))
    return lines

def cat_vectors(lines, clusters, classmap, win=2):
    """Для каждого частого слова: вектор обогащения со-встречи с каждым кластером C_k
    (в окне ±win внутри строки), нормированный на базовую частоту кластера."""
    freq=collections.Counter(w for _,ws in lines for w in ws)
    ncl=max(clusters.values())+1 if clusters else 0
    # базовая доля токенов каждого кластера
    tot=sum(freq.values())
    clbase=[0]*ncl
    for w,c in clusters.items(): clbase[c]+=freq.get(w,0)
    clbase=[x/tot for x in clbase]
    co={w:[0]*ncl for w in freq}
    ctx={w:0 for w in freq}
    for _,ws in lines:
        for i,w in enumerate(ws):
            lo=max(0,i-win); hi=min(len(ws),i+win+1)
            for j in range(lo,hi):
                if j==i: continue
                ctx[w]+=1
                c=clusters.get(ws[j])
                if c is not None: co[w][c]+=1
    vec={}
    for w in freq:
        if ctx[w]<5: continue
        v=[]
        for k in range(ncl):
            obs=co[w][k]/ctx[w]
            v.append(math.log((obs+1e-3)/(clbase[k]+1e-3)))
        vec[w]=v
    return vec, freq

def predict_cluster(vec, clusters, freq, minf=10):
    """Q1: по категориальному вектору соседей предсказать СОБСТВЕННЫЙ кластер слова (LOO, ближ.центроид)."""
    items=[(w,clusters[w]) for w in vec if w in clusters and freq[w]>=minf]
    if len(items)<20: return float('nan'), 0
    byc=collections.defaultdict(list)
    for w,c in items: byc[c].append(w)
    byc={c:ws for c,ws in byc.items() if len(ws)>=3}
    items=[(w,c) for w,c in items if c in byc]
    def cent(ws,exclude=None):
        ws=[w for w in ws if w!=exclude]
        if not ws: return None
        dim=len(vec[ws[0]]); return [sum(vec[w][j] for w in ws)/len(ws) for j in range(dim)]
    ok=0
    for w,c in items:
        cents={cc:cent(ws,exclude=w) for cc,ws in byc.items()}
        cents={cc:v for cc,v in cents.items() if v}
        pred=min(cents,key=lambda cc:sum((vec[w][j]-cents[cc][j])**2 for j in range(len(cents[cc]))))
        ok+= (pred==c)
    return ok/len(items), len(items)

def fingerprint_cells(vec, clusters, classmap, secmap, freq, minf=10, nbin=3):
    """Q2: полный отпечаток = (куздра-класс, топ-раздел, бины категориального вектора).
    Возвращает размеры ячеек эквивалентности."""
    def binv(v):
        # знак+грубый бин каждого измерения
        return tuple(0 if x<-0.5 else (2 if x>0.5 else 1) for x in v)
    fp={}
    for w in vec:
        if freq[w]<minf: continue
        cls=classmap.get(w,{}).get('class','?')
        s=secmap.get(w,'?')
        fp[w]=(cls,s,binv(vec[w]))
    cells=collections.Counter(fp.values())
    sizes=collections.Counter()
    for w,f in fp.items(): sizes[cells[f]]+=1
    return fp, cells, sizes

def dominant_sec(lines):
    persec=collections.defaultdict(collections.Counter)
    for fo,ws in lines:
        s=sec(fo)
        for w in ws: persec[w][s]+=1
    return {w:c.most_common(1)[0][0] for w,c in persec.items()}

def main():
    ku=json.load(open(KU,encoding='utf-8'))
    clusters={w:c for w,c in ku['clusters'].items()}
    classmap=ku['classes']
    lines=load_lines()
    secmap=dominant_sec(lines)
    vec,freq=cat_vectors(lines,clusters,classmap)

    print("Q1 — РАЗРЕШАЮЩАЯ СИЛА категориальных кругов (предсказывают ли категории соседей")
    print("     собственный кластер слова, held-out ближ.центроид):")
    acc,n=predict_cluster(vec,clusters,freq)
    # база: угадывать самый крупный кластер
    cl_sizes=collections.Counter(clusters[w] for w in vec if w in clusters and freq[w]>=10)
    base=cl_sizes.most_common(1)[0][1]/sum(cl_sizes.values()) if cl_sizes else 0
    print(f"     REAL: точность {acc:.3f} на {n} словах (база-мажор {base:.3f})")

    # graphwalk-нуль
    from gen_battery import load as gb_load
    from gen_graphwalk import generate_walk
    gl=generate_walk(gb_load())
    glines=[(fo,ws) for fo,_,ws in gl]
    gvec,gfreq=cat_vectors(glines,clusters,classmap)
    gacc,gn=predict_cluster(gvec,clusters,gfreq)
    print(f"     NULL(graphwalk): точность {gacc:.3f} на {gn} словах")
    print(f"     → {'категории несут структуру сверх генерации' if acc>gacc+0.08 else 'НЕ выше генерации: разрешающая сила = артефакт само-цитирования'}")

    print("\nQ2 — РАЗМЕР СМЫСЛОВОЙ ЯЧЕЙКИ (класс ∩ раздел ∩ категориальный профиль):")
    fp,cells,sizes=fingerprint_cells(vec,clusters,classmap,secmap,freq)
    nwords=sum(sizes.values()); ncells=len(cells)
    singl=sizes.get(1,0)
    meancell=nwords/ncells if ncells else 0
    print(f"     REAL: {nwords} слов → {ncells} ячеек, синглтонов {singl} ({100*singl/nwords:.0f}%), "
          f"средний размер ячейки {meancell:.1f}, макс {max(cells.values())}")
    gsecmap=dominant_sec(glines)
    gfp,gcells,gsizes=fingerprint_cells(gvec,clusters,classmap,gsecmap,gfreq)
    gn2=sum(gsizes.values()); gnc=len(gcells)
    print(f"     NULL: {gn2} слов → {gnc} ячеек, синглтонов {gsizes.get(1,0)} "
          f"({100*gsizes.get(1,0)/gn2:.0f}%), средний {gn2/gnc:.1f}")
    verdict_q2 = singl/nwords > gsizes.get(1,0)/gn2 + 0.10
    print(f"     → {'ячейки РЕАЛЬНО мельче генерации (триангуляция что-то даёт)' if verdict_q2 else 'структура ячеек как у генерации: триангуляция не сходится к смыслу'}")

    print("\nQ3 — РЫЧАГ РАСПРОСТРАНЕНИЯ (якорим 1 слово → сколько соседей по отпечатку уникальны):")
    # для каждого слова: размер его ячейки = сколько слов неотличимо от него
    csize={w:cells[fp[w]] for w in fp}
    dist=collections.Counter(csize.values())
    inbig=sum(1 for w in fp if csize[w]>=5)
    print(f"     распределение размеров ячейки, где стоит слово: "
          +", ".join(f"{s}:{dist[s]}" for s in sorted(dist)[:8]))
    print(f"     слов в ячейках ≥5 (взаимозаменяемы, якорь не различает): {inbig}/{len(fp)} "
          f"({100*inbig/len(fp):.0f}%)")
    print(f"     медиана размера ячейки слова: {sorted(csize.values())[len(csize)//2]}")

    # примеры крупных ячеек
    bycell=collections.defaultdict(list)
    for w in fp: bycell[fp[w]].append(w)
    big=sorted(bycell.values(),key=len,reverse=True)[:3]
    print("\n     Примеры взаимозаменяемых групп (один отпечаток — смысл разделить нечем):")
    for g in big:
        g=sorted(g,key=lambda w:-freq[w])
        print(f"       [{len(g)} слов] {', '.join(g[:12])}")

    out={'q1':{'real':round(acc,3),'null':round(gacc,3),'n':n,'base':round(base,3)},
         'q2':{'singletons_pct':round(100*singl/nwords,1),'null_singletons_pct':round(100*gsizes.get(1,0)/gn2,1),
               'mean_cell':round(meancell,2),'ncells':ncells,'nwords':nwords},
         'q3':{'in_big_cells_pct':round(100*inbig/len(fp),1),'median_cell':sorted(csize.values())[len(csize)//2]}}
    json.dump(out,open(os.path.join(BASE,'analysis','category_triangulation.json'),'w',encoding='utf-8'),
              ensure_ascii=False,indent=1)
    print("\nСохранено: analysis/category_triangulation.json")
    print("\nСВОДКА: триангуляция сходится к смыслу ⇔ (Q1 real≫null) И (Q2 синглтоны≫null) И (Q3 мало крупных ячеек).")

if __name__=='__main__':
    main()
