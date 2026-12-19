# -*- coding: utf-8 -*-
"""
ГИПОТЕЗА СЕГМЕНТАЦИИ: пробелы Войнича — НЕ границы слов. Если одна смысловая единица =
несколько токенов (verbose/номенклатор, как в Naibbe), то пословный анализ на кривых
единицах. Тесты:
 1) PMI смежных токенов (в пределах строки) — есть ли сильные "склейки" (связанные морфемы)?
 2) "Связанность": насколько детерминирован правый сосед токена (высокая => не свободное слово).
 3) РЕ-СЕГМЕНТАЦИЯ: склеиваем пары с высоким PMI, меряем, стало ли ЯЗЫКОПОДОБНЕЕ
    (разброс длины, наклон Ципфа, инфо порядка слов ΔH).
 4) ВАЛИДАЦИЯ на Naibbe: там единицы ЗАВЕДОМО раздроблены (1 лат.слово->неск.токенов).
    Восстанавливает ли склейка более языкоподобную структуру? Если да — метод рабочий.
"""
import os, sys, json, math, collections, random, re, unicodedata
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2025)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,"analysis","corpus.json")
NAIBBE=r"C:\Users\vover\AppData\Local\Temp\claude\C--Users-vover-OneDrive-----------antigravity-voinich\07ae6b70-4379-4e66-aacc-569de3081bd5\scratchpad\naibbe-cipher\encrypted\nathist_output_ciphertext_respaced.txt"

def voy_lines():
    d=json.load(open(CORPUS,encoding='utf-8'))
    return [[w for w in ln['words'] if '?' not in w and '*' not in w] for ln in d['lines'] if ln['words']]

def naibbe_lines():
    raw=open(NAIBBE,encoding='utf-8').read()
    return [[w for w in l.split() if w and '?' not in w] for l in raw.split('\n') if l.strip()]

def latin_lines(n=1500):
    raw=open(os.path.join(BASE,"data","ref","latin.txt"),encoding='utf-8',errors='ignore').read()
    t=unicodedata.normalize('NFKD',raw.lower()); t=''.join(c for c in t if not unicodedata.combining(c))
    t=re.sub(r'[^a-z .]',' ',t)
    return [[w for w in s.split() if w] for s in t.split('.') if s.split()][:n]

# ---------- метрики ----------
def bigrams(lines):
    bi=collections.Counter(); uni=collections.Counter()
    for ws in lines:
        for w in ws: uni[w]+=1
        for a,b in zip(ws,ws[1:]): bi[(a,b)]+=1
    return bi,uni

def pmi_top(lines, minc=12, topn=15):
    bi,uni=bigrams(lines); N=sum(bi.values()); U=sum(uni.values())
    out=[]
    for (a,b),c in bi.items():
        if c<minc: continue
        pmi=math.log2((c/N)/((uni[a]/U)*(uni[b]/U)))
        out.append((pmi,c,a,b))
    out.sort(reverse=True)
    return out[:topn], N

def boundness(lines, minc=20):
    """для частых токенов: max P(правый сосед | токен). Высокая => связанная морфема."""
    right=collections.defaultdict(collections.Counter); tot=collections.Counter()
    for ws in lines:
        for a,b in zip(ws,ws[1:]): right[a][b]+=1; tot[a]+=1
    vals=[]
    for a,c in tot.items():
        if c>=minc: vals.append(right[a].most_common(1)[0][1]/c)
    return vals

def zipf_slope(lines):
    uni=collections.Counter(w for ws in lines for w in ws)
    ranks=sorted(uni.values(),reverse=True)[:1000]
    xs=[math.log(i+1) for i in range(len(ranks))]; ys=[math.log(v) for v in ranks]
    n=len(xs); sx=sum(xs);sy=sum(ys);sxx=sum(x*x for x in xs);sxy=sum(x*y for x,y in zip(xs,ys))
    return (n*sxy-sx*sy)/(n*sxx-sx*sx)

def len_cv(lines):
    ls=[len(w) for ws in lines for w in ws]
    m=sum(ls)/len(ls); v=sum((x-m)**2 for x in ls)/len(ls)
    return m, v**0.5/m

def dH_order(lines, trials=4):
    seq=[w for ws in lines for w in ws]
    def H2(s):
        bi=collections.Counter(zip(s,s[1:])); uni=collections.Counter(s[:-1]); n=sum(bi.values())
        return -sum((c/n)*math.log2(c/uni[a]) for (a,b),c in bi.items())
    base=H2(seq); ds=[]
    for _ in range(trials):
        s=seq[:]; random.shuffle(s); ds.append(H2(s)-base)
    return sum(ds)/len(ds)

def resegment(lines, pmi_thresh, minc=12):
    """жадно склеиваем смежные пары с PMI>=порога в одну единицу."""
    bi,uni=bigrams(lines); N=sum(bi.values()); U=sum(uni.values())
    glue=set()
    for (a,b),c in bi.items():
        if c>=minc:
            pmi=math.log2((c/N)/((uni[a]/U)*(uni[b]/U)))
            if pmi>=pmi_thresh: glue.add((a,b))
    out=[]
    for ws in lines:
        merged=[]; i=0
        while i<len(ws):
            if i<len(ws)-1 and (ws[i],ws[i+1]) in glue:
                merged.append(ws[i]+'.'+ws[i+1]); i+=2
            else: merged.append(ws[i]); i+=1
        out.append(merged)
    return out, len(glue)

def profile(name, lines):
    m,cv=len_cv(lines); z=zipf_slope(lines); d=dH_order(lines)
    tt=len(set(w for ws in lines for w in ws))/sum(len(ws) for ws in lines)
    print(f"  {name:26s} длина {m:5.2f} CV {cv:.2f} | Ципф {z:6.2f} | ΔH {d:.3f} | TT {tt:.3f}")
    return d

def main():
    voy=voy_lines(); nai=naibbe_lines(); lat=latin_lines()
    print("=== 1. Топ-PMI смежных токенов (склейки) ===")
    for name,lines in [('ВОЙНИЧ',voy),('латынь',lat),('Naibbe',nai)]:
        top,N=pmi_top(lines)
        print(f"  [{name}] топ склеек: "+", ".join(f"{a}+{b}({c})" for _,c,a,b in top[:6]))
    print()

    print("=== 2. 'Связанность' (max P(правый сосед|токен)), медиана и доля >0.5 ===")
    for name,lines in [('ВОЙНИЧ',voy),('латынь',lat),('Naibbe',nai)]:
        v=boundness(lines); v.sort(); med=v[len(v)//2]; hi=sum(1 for x in v if x>0.5)/len(v)
        print(f"  {name:8s} медиана={med:.3f}  доля токенов с детерм.соседом(>0.5)={hi*100:.0f}%")
    print("  (высокая связанность => токены не свободные слова, а морфемы)")
    print()

    print("=== 3+4. РЕ-СЕГМЕНТАЦИЯ: язык-подобие ДО и ПОСЛЕ склейки высоко-PMI пар ===")
    print("  (эталон латыни для ориентира; Naibbe — валидация: там дробление ЗАВЕДОМО есть)")
    profile("латынь (эталон слов)", lat)
    print("  -- Войнич --")
    profile("Войнич исходный", voy)
    for th in [3.0, 2.0]:
        rv,g=resegment(voy, th)
        profile(f"Войнич склейка PMI>{th} ({g}пар)", rv)
    print("  -- Naibbe (валидация метода) --")
    profile("Naibbe исходный", nai)
    for th in [3.0, 2.0]:
        rn,g=resegment(nai, th)
        profile(f"Naibbe склейка PMI>{th} ({g}пар)", rn)
    print()
    print("ЧТЕНИЕ: если склейка двигает Войнич к латыни (CV длины ВВЕРХ, ΔH ВВЕРХ) — пробелы")
    print("пере-сегментировали, реальные единицы крупнее. Naibbe показывает, сколько метод даёт")
    print("на ЗАВЕДОМО раздроблённом осмысленном тексте (положительный контроль).")

if __name__=='__main__':
    main()
