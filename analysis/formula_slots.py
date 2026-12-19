# -*- coding: utf-8 -*-
"""
ФОРМУЛЬНЫЕ СЛОТЫ как МАССОВЫЙ внешний якорь (ответ на «изготовить якорь из не-войничевой инфо»).

Логика: точечный якорь (1 слово) НЕ распространяется — доказано (этапы 16/19: внутренняя
структура его не проводит, плато ~50, остаток 5.31 бит/код). Значит изготовленный внешний
якорь обязан быть МАССОВЫМ. Единственный массовый путь, не завязанный на химерные рисунки, —
ЖАНРОВЫЙ СКЕЛЕТ: заговоры/рецепты/литании внешне (независимо от Войнича) имеют ФИКСИРОВАННЫЕ
формулы в фиксированных позициях (инципит «Recipe/Take», зачин молитвы, замыкающее «amen»,
рефрен литании). Если у Войнича повторяющиеся фразы ПОЗИЦИОННО ЗАПЕРТЫ на границах единиц
(начало/конец абзаца-строки) СВЕРХ нуль-генератора с тем же LAAFU — жанровые формулы дают
массовый набор слот-ограничений, и внешний формулярий (Voynich-independent) их метит.

Если позиционная запертость повторов НЕ выше графа-генератора — «формульность» = уже известный
LAAFU + само-цитирование, внешний формулярий метить нечего, путь массового якоря закрыт.

Метрики (real vs graphwalk-null vs shuffle-within-line):
  A. Концентрация абзац-инициалей: доля токенов старта абзаца (line==1), покрытая топ-K типами.
  B. Повторные ФРАЗЫ (2-3-грам, freq>=3): доля вхождений на границе (line-initial|final).
  C. Есть ли РАЗНЫЕ инвентари для старта абзаца vs конца (инципит≠замыкание — подпись формулы)?
"""
import re, os, sys, json, math, random, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
random.seed(67)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,'analysis','corpus.json')

def load_struct():
    """Список фолио → список строк(списки слов). line==1 считаем стартом абзаца."""
    d=json.load(open(CORPUS,encoding='utf-8'))
    fol=collections.OrderedDict()
    for ln in d['lines']:
        ws=[w for w in ln['words'] if '?' not in w and '*' not in w]
        if not ws: continue
        fol.setdefault(ln['folio'],[]).append((ln['line'],ws))
    return fol

def graphwalk_struct():
    from gen_battery import load as gb_load
    from gen_graphwalk import generate_walk
    gl=generate_walk(gb_load())
    fol=collections.OrderedDict()
    # gen_battery lines: (folio,lang,words) — восстановим строки по исходным длинам
    d=json.load(open(CORPUS,encoding='utf-8'))
    reallines=[(ln['folio'],ln['line'],len([w for w in ln['words'] if '?' not in w and '*' not in w]))
               for ln in d['lines'] if [w for w in ln['words'] if '?' not in w and '*' not in w]]
    flat=[w for _,_,ws in gl for w in ws]
    idx=0; out=collections.OrderedDict()
    for fo,lno,L in reallines:
        seg=flat[idx:idx+L]; idx+=L
        if seg: out.setdefault(fo,[]).append((lno,seg))
    return out

def para_initial_concentration(fol, K=10):
    starts=[ws[0] for lines in fol.values() for lno,ws in lines if lno==1]
    if not starts: return 0,0
    c=collections.Counter(starts); top=sum(n for _,n in c.most_common(K))
    return top/len(starts), len(starts)

def line_boundary_share_of_repeats(fol, n=2, minf=3):
    """Доля вхождений повторных n-грамм, что начинаются на позиции 0 строки или кончаются на последней."""
    grams=collections.Counter()
    occ=[]
    for lines in fol.values():
        for lno,ws in lines:
            for i in range(len(ws)-n+1):
                g=tuple(ws[i:i+n]); grams[g]+=1
                occ.append((g,i,i+n,len(ws)))
    rep=set(g for g,c in grams.items() if c>=minf)
    tot=0; bnd=0
    for g,a,b,L in occ:
        if g not in rep: continue
        tot+=1
        if a==0 or b==L: bnd+=1
    # базовая доля границ у случайной n-граммы той же длины
    base_tot=0; base_bnd=0
    for g,a,b,L in occ:
        base_tot+=1
        if a==0 or b==L: base_bnd+=1
    return (bnd/tot if tot else 0),(base_bnd/base_tot if base_tot else 0), len(rep), tot

def incipit_vs_closing(fol, K=8):
    ini=collections.Counter(); fin=collections.Counter()
    for lines in fol.values():
        for lno,ws in lines:
            if lno==1: ini[ws[0]]+=1
            fin[ws[-1]]+=1
    ti=set(w for w,_ in ini.most_common(K)); tf=set(w for w,_ in fin.most_common(K))
    jac=len(ti&tf)/len(ti|tf) if (ti|tf) else 0
    return ti,tf,jac

def report(name, fol):
    conc,ns=para_initial_concentration(fol)
    b2,base2,nrep2,tot2=line_boundary_share_of_repeats(fol,2)
    b3,base3,nrep3,tot3=line_boundary_share_of_repeats(fol,3)
    ti,tf,jac=incipit_vs_closing(fol)
    print(f"\n[{name}]")
    print(f"  A. концентрация абзац-инициалей (топ-10 покрывают): {conc:.2f} из {ns} стартов")
    print(f"  B. повторные 2-грам ({nrep2} типов): доля на границе строки {b2:.2f} (база {base2:.2f}, лифт {b2-base2:+.2f})")
    print(f"     повторные 3-грам ({nrep3} типов): доля на границе {b3:.2f} (база {base3:.2f}, лифт {b3-base3:+.2f})")
    print(f"  C. инципит≠замыкание (Жаккар топ-8 старт vs конец): {jac:.2f} (низкий=разные инвентари=формульность)")
    return {'conc':conc,'b2':b2,'base2':base2,'b3':b3,'base3':base3,'jac':jac}

def main():
    print("ФОРМУЛЬНЫЕ СЛОТЫ: позиционно ли заперты повторы (жанровый скелет) СВЕРХ нуль-генератора?")
    real=load_struct()
    r=report("ВОЙНИЧ",real)
    g=report("graphwalk-НУЛЬ (тот же LAAFU)",graphwalk_struct())
    # shuffle-within-line контроль
    sh=collections.OrderedDict()
    for fo,lines in real.items():
        sh[fo]=[]
        for lno,ws in lines:
            w2=ws[:]; random.shuffle(w2); sh[fo].append((lno,w2))
    s=report("shuffle-внутри-строки",sh)
    print("\n"+"="*70)
    print("ВЕРДИКТ (массовый жанровый якорь жив ⇔ Войнич заметно превышает graphwalk по A/B и ниже по C):")
    dconc=r['conc']-g['conc']; db=(r['b2']-r['base2'])-(g['b2']-g['base2'])
    print(f"  Δконцентрация инициалей vs null: {dconc:+.2f}")
    print(f"  Δлифт границы (повт.2-грам) vs null: {db:+.2f}")
    print(f"  инципит/замыкание Жаккар: Войнич {r['jac']:.2f} vs null {g['jac']:.2f}")
    live = dconc>0.10 or db>0.10
    print("  → "+("⚠️ есть превышение над генератором — жанровый скелет может нести слот-структуру,\n"
                  "     достойную сопоставления с внешним формулярием (заговоры/рецепты)."
                  if live else
                  "❌ позиционная запертость повторов НЕ выше графа-генератора: «формульность» —\n"
                  "     это уже известный LAAFU + само-цитирование, а не жанровые формулы. Внешнему\n"
                  "     формулярию метить нечего; массовый якорь этим путём не изготавливается."))
    json.dump({'real':r,'null':g,'shuffle':s,'live':live},
              open(os.path.join(BASE,'analysis','formula_slots.json'),'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    print("\nСохранено: analysis/formula_slots.json")

if __name__=='__main__':
    main()
