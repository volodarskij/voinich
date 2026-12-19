# -*- coding: utf-8 -*-
"""
Parisel 2026 Layer 3: НЕЗАВИСИМАЯ градиентная d/l-ось — соотношение глифов d vs l варьирует
непрерывно по фолио, ортогональна boolean-switch (r=-0.016), но сильнейший категориальный
маркер A/B (Cramér's V=0.375). Мы её явно НЕ выделяли — воспроизводим для синхронизации модели.

Тест: по фолио доля d/(d+l). (1) overdispersion (градиент, не бит?); (2) корреляция с A/B;
(3) ортогональность к ch/sh-switch (r с долей cho). Нуль — биномиальный разброс.
"""
import os, sys, json, collections, math, statistics
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,"analysis","corpus.json")
EVA=set('oeaydiklrtnqshcpfmg')
def next_after(w,di):
    out=[];i=0
    while i<len(w):
        if w.startswith(di,i): j=i+len(di); out.append(w[j] if j<len(w) else '#'); i=j
        else: i+=1
    return out
def main():
    d=json.load(open(CORPUS,encoding='utf-8'))
    dl=collections.defaultdict(lambda:[0,0]); cho=collections.defaultdict(lambda:[0,0]); lang={}
    lv=collections.defaultdict(collections.Counter)
    for ln in d['lines']:
        fo=ln['folio']; lv[fo][ln.get('lang')]+=1
        for w in ln['words']:
            if w and all(c in EVA for c in w):
                dl[fo][0]+=w.count('d'); dl[fo][1]+=w.count('l')
                for di in ('ch','sh'):
                    for nx in next_after(w,di):
                        if nx=='o': cho[fo][0]+=1
                        elif nx=='e': cho[fo][1]+=1
    for fo,c in lv.items(): lang[fo]=c.most_common(1)[0][0]
    rows=[]
    for fo in dl:
        dd,ll=dl[fo];
        if dd+ll<20: continue
        r_dl=dd/(dd+ll)
        co,ce=cho[fo]; r_cho=co/(co+ce) if co+ce>=10 else None
        rows.append((fo,r_dl,r_cho,lang.get(fo)))
    dls=[r[1] for r in rows]
    print(f"Фолио: {len(rows)}. Доля d/(d+l): медиана={statistics.median(dls):.2f}")
    # overdispersion
    p=sum(dl[fo][0] for fo,_,_,_ in rows)/sum(dl[fo][0]+dl[fo][1] for fo,_,_,_ in rows)
    ns=[dl[fo][0]+dl[fo][1] for fo,_,_,_ in rows]
    exp=statistics.mean(math.sqrt(p*(1-p)/n) for n in ns); obs=statistics.pstdev(dls)
    print(f"overdispersion d/l = {obs/exp:.1f}x (>>1 => градиентная ось реальна)")
    A=[r[1] for r in rows if r[3]=='A']; B=[r[1] for r in rows if r[3]=='B']
    print(f"d/(d+l): A={statistics.mean(A):.2f} (n={len(A)})  B={statistics.mean(B):.2f} (n={len(B)}) -> маркер A/B")
    # ортогональность к cho-switch
    pair=[(r[1],r[2]) for r in rows if r[2] is not None]
    if len(pair)>10:
        xs=[a for a,b in pair]; ys=[b for a,b in pair]
        mx=statistics.mean(xs); my=statistics.mean(ys)
        cov=sum((a-mx)*(b-my) for a,b in pair)/len(pair)
        r=cov/(statistics.pstdev(xs)*statistics.pstdev(ys)+1e-9)
        print(f"корреляция d/l-оси с ch/sh-switch: r={r:+.3f} (Parisel: ~0, ортогональны)")
    print("\nВывод: если overdispersion>>1, A/B-разделение есть, и r~0 с switch — воспроизведён")
    print("Layer 3 Parisel (независимая ось). Наша модель = трёхслойная структура Parisel + ядро-номенклатор.")

if __name__=='__main__':
    main()
