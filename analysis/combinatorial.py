# -*- coding: utf-8 -*-
"""
СВЕЖАЯ ГИПОТЕЗА (что все могли упустить): Войнич — КОМБИНАТОРНАЯ система (волвель-колёса /
Ars combinatoria Р. Луллия, XIII-XV вв.). Слово = комбинация значений в фикс. слотах-колёсах.
Объясняет разом: сверхразложимость, слотовую грамматику, соседей-ED1 (шаг колеса=1 правка),
низкую энтропию, слабый порядок слов.
Тест-различитель КОМБИНАТОРИКА vs ЯЗЫК:
 (1) НЕЗАВИСИМОСТЬ слотов: взаимная инфо MI(слот_i;слот_j). Комбинаторика -> слоты независимы
     (низкая MI сверх нуля). Язык -> основа выбирает класс суффиксов (высокая MI, склонения).
 (2) Плотность комбинаций: доля реализованных (преф×суф) сочетаний. Комбинаторика -> высокая.
 (3) Соседи-ED1: в каком слоте отличие? Колесо -> концентрация в ОДНОМ слоте.
Сравнение с латынью/окситанским (та же 3-слот схема) и с внутренним нуль-шифлом.
"""
import os, sys, json, collections, math, random, re, unicodedata
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paradigm import seg  # (pre, stem, suf) для Войнича
random.seed(2025)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,"analysis","corpus.json")

def voy_toks():
    d=json.load(open(CORPUS,encoding='utf-8'))
    return [w for ln in d['lines'] for w in ln['words'] if '?' not in w and '*' not in w]

# для языков — аналогичная 3-слот схема (общие романские префиксы/суффиксы)
LSUF=sorted({'tion','ment','ent','ant','ero','are','ere','ire','ita','ato','ata','are','os','as','es','is','us','um','em','am','a','o','e','s','i','n','r','m','t'},key=len,reverse=True)
LPRE=sorted({'con','com','per','pro','des','dis','re','de','in','en','es','a','o'},key=len,reverse=True)
def lseg(w):
    pre=''
    for p in LPRE:
        if w.startswith(p) and len(w)-len(p)>=2: pre=p;break
    rest=w[len(pre):]; suf=''
    for s in LSUF:
        if rest.endswith(s) and len(rest)-len(s)>=1: suf=s;break
    return pre, rest[:len(rest)-len(suf)], suf

def MI(pairs):
    """нормированная взаимная инфо между двумя слотами по списку (x,y)."""
    n=len(pairs); px=collections.Counter(a for a,b in pairs); py=collections.Counter(b for a,b in pairs)
    pxy=collections.Counter(pairs)
    mi=0.0
    for (a,b),c in pxy.items():
        mi+=(c/n)*math.log2((c/n)/((px[a]/n)*(py[b]/n)))
    Hx=-sum((v/n)*math.log2(v/n) for v in px.values())
    Hy=-sum((v/n)*math.log2(v/n) for v in py.values())
    return mi/min(Hx,Hy) if min(Hx,Hy)>0 else 0

def excess_MI(triples, i, j):
    """MI(слот i; слот j) минус нуль (независимый шафл слота j) — убирает смещение выборки."""
    pairs=[(t[i],t[j]) for t in triples]
    obs=MI(pairs)
    col_j=[t[j] for t in triples]; random.shuffle(col_j)
    null=MI([(t[i],col_j[k]) for k,t in enumerate(triples)])
    return obs, obs-null

def density(triples):
    pre=[t[0] for t in triples]; suf=[t[2] for t in triples]
    topp=[x for x,_ in collections.Counter(pre).most_common(12)]
    tops=[x for x,_ in collections.Counter(suf).most_common(12)]
    seen=set((t[0],t[2]) for t in triples if t[0] in topp and t[2] in tops)
    return len(seen)/(len(topp)*len(tops))

def analyze(name, toks, segf):
    tri=[segf(w) for w in toks]
    tri=[t for t in tri if t[1]!='' ]  # с непустой основой
    print(f"\n=== {name} (n={len(tri)}) ===")
    for (i,j,lab) in [(0,1,'префикс~основа'),(1,2,'основа~суффикс'),(0,2,'префикс~суффикс')]:
        obs,exc=excess_MI(tri,i,j)
        print(f"  MI({lab:16s}) = {obs:.3f} | сверх нуля = {exc:.3f}")
    print(f"  плотность комбинаций преф×суф (топ-12×12): {density(tri):.2f}")
    return tri

def ed1_slot(toks, segf, limit=20000):
    """для соседних слов на edit-distance 1: в каком слоте отличие."""
    slots=collections.Counter(); npairs=0
    for a,b in zip(toks[:limit], toks[1:limit]):
        # быстрый ED1-фильтр
        if abs(len(a)-len(b))>1: continue
        if a==b: continue
        pa=segf(a); pb=segf(b)
        diff=[k for k in range(3) if pa[k]!=pb[k]]
        if len(diff)==1: slots[('pre','stem','suf')[diff[0]]]+=1; npairs+=1
    return slots, npairs

def main():
    voy=voy_toks()
    tri=analyze("ВОЙНИЧ (pre/stem/suf)", voy, seg)
    # КОМБИНАТОРНЫЙ НУЛЬ: независимая выборка слотов из маргиналей Войнича -> эталон "чистые колёса"
    pres=[t[0] for t in tri]; stems=[t[1] for t in tri]; sufs=[t[2] for t in tri]
    comb=[(random.choice(pres),random.choice(stems),random.choice(sufs)) for _ in range(len(tri))]
    print("  [комбинаторный нуль — независимые слоты]:")
    for (i,j,lab) in [(1,2,'основа~суффикс')]:
        obs,exc=excess_MI(comb,i,j); print(f"    MI({lab}) сверх нуля = {exc:.3f} (эталон 'чистая комбинаторика')")
    # соседи-ED1: концентрация слота
    sl,n=ed1_slot(voy, seg)
    tot=sum(sl.values()) or 1
    print(f"  соседи, отличающиеся ровно в ОДНОМ слоте: {tot}")
    print(f"    распределение слота-отличия: "+" ".join(f"{k}={sl[k]/tot:.0%}" for k in ['pre','stem','suf']))

    # языки-эталоны
    for name,fn in [('latin','latin'),('OCCITAN',None)]:
        if name=='OCCITAN':
            path=r"C:\Users\vover\AppData\Local\Temp\claude\C--Users-vover-OneDrive-----------antigravity-voinich\07ae6b70-4379-4e66-aacc-569de3081bd5\scratchpad\occitan_clean.txt"
            words=open(path,encoding='utf-8').read().split() if os.path.exists(path) else []
        else:
            raw=open(os.path.join(BASE,'data','ref',fn+'.txt'),encoding='utf-8',errors='ignore').read()
            t=unicodedata.normalize('NFKD',raw.lower()); t=''.join(c for c in t if not unicodedata.combining(c))
            words=[w for w in re.findall(r'[a-z]+',t) if len(w)>=3][:20000]
        if words: analyze(name+" (crude 3-slot)", words, lseg)

    print("\nЧТЕНИЕ:")
    print("  Если у Войнича MI(основа~суффикс) сверх-нуля НИЗКАЯ (слоты независимы) И плотность")
    print("  комбинаций ВЫСОКАЯ И соседи-ED1 концентрируются в одном слоте — это КОМБИНАТОРНАЯ")
    print("  система (волвель/Луллий), а не язык (у языка основа~суффикс сильно коррелируют = склонения).")

if __name__=='__main__':
    main()
