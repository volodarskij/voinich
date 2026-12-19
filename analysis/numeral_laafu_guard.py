# -*- coding: utf-8 -*-
"""
LAAFU-защищённый второй прогон индукции числительных: первый прогон (numeral_induction.py)
дал топ-кандидатов с 68-100% строчно-конечных вхождений (база 13.9%) — ось поймала
строчно-концевые аллографы (-m), т.е. слой макета, а не класс слов. Здесь последнее слово
каждой строки ВЫБРАСЫВАЕТСЯ (у Войнича и у нуль-генератора одинаково): настоящие
числительные бегущего текста живут и в середине строки, аллографы конца строки исчезают.
"""
import re, os, sys, json, math, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from numeral_induction import (features, zscore, unit, centroid, dot,
                               load_langs, lang_axis, FAMILY, FEATNAMES, BASE, CORPUS)

def main():
    print("Калибровка осей на референс-языках (как в первом прогоне)...")
    data=load_langs()
    axes={l:lang_axis(d) for l,d in data.items() if len(d['seeds'])>=5}
    ax=unit(centroid(list(axes.values())))

    d=json.load(open(CORPUS,encoding='utf-8'))
    lines=[]; endshare=collections.Counter(); tot=collections.Counter()
    for ln in d['lines']:
        ws=[w for w in ln['words'] if '?' not in w and '*' not in w]
        if not ws: continue
        for w in ws: tot[w]+=1
        endshare[ws[-1]]+=1
        if len(ws)>=2: lines.append(ws[:-1])   # LAAFU-guard: без последнего слова
    stream=[w for ln in lines for w in ln]
    F,freq=features(stream,lines,minfreq=10)
    Z=zscore(F)
    score={t:dot(z,ax) for t,z in Z.items()}
    ranked=sorted(score.items(),key=lambda kv:-kv[1])
    print(f"\nВОЙНИЧ без концов строк: {len(Z)} типов freq>=10. Топ-25:")
    print(f"{'слово':14s} {'скор':>6s} {'freq':>5s} {'%конец(ориг)':>12s}")
    for t,s in ranked[:25]:
        es=endshare[t]/tot[t] if tot[t] else 0
        print(f"{t:14s} {s:6.2f} {freq[t]:5d} {es:12.0%}")

    print("\nНуль-контроль graphwalk (тот же guard, 5 прогонов):")
    from gen_battery import load as gb_load
    from gen_graphwalk import generate_walk
    gl_lines=gb_load()
    real30=sum(s for _,s in ranked[:30])/30
    realq99=sorted(score.values())[int(0.99*len(score))]
    nulls=[]
    for r in range(5):
        gl=generate_walk(gl_lines)
        glines=[ws[:-1] for _,_,ws in gl if len(ws)>=2]
        gstream=[w for ln in glines for w in ln]
        gF,_=features(gstream,glines,minfreq=10)
        gZ=zscore(gF)
        gsc=sorted((dot(z,ax) for z in gZ.values()),reverse=True)
        nulls.append((sum(gsc[:30])/30, gsc[int(0.01*len(gsc))]))
    nm=sum(x[0] for x in nulls)/5; nsd=math.sqrt(sum((x[0]-nm)**2 for x in nulls)/5) or 1e-9
    nq=sum(x[1] for x in nulls)/5
    z30=(real30-nm)/nsd
    print(f"  топ-30 средний скор: REAL={real30:.2f}, NULL={nm:.2f}±{nsd:.2f}, z={z30:+.1f}")
    print(f"  q99: REAL={realq99:.2f}, NULL={nq:.2f}")
    print("  |z|<3 → и без слоя макета хвост воспроизводим порождением: класса числительных не видно")

if __name__=='__main__':
    main()
