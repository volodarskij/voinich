# -*- coding: utf-8 -*-
"""
ЛИД ВЕБ-СКАУТА №5 (никем не опубликовано): метки нимф зодиака vs ЛУННЫЕ СТОЯНКИ.
Наш прошлый тест (zodiac_ordinal) проверял период 30 (день/градус ВНУТРИ знака) — нуль.
НО стоянок 28 (ширина 12.857°), деканов 36 (10°) — их границы идут ПОПЕРЁК знаков,
и период 28/36 мы НЕ проверяли.

Гипотеза: если метка нимфы кодирует имя лунной стоянки/декана, то нимфы одного
сегмента должны быть похожее нимф соседних сегментов ПРИ ТОМ ЖЕ угловом расстоянии.

Метод: свип по ширине сегмента w=5..20° (шаг 0.25°); для каждой w — максимум по фазе
D(w) = mean sim(пары в одном сегменте) − mean sim(пары через границу),
где пары ТОЛЬКО внутри знака и стратифицированы по |Δ°| (2..10°) — это убивает
конфаунд самоподобия соседей (similarity падает с расстоянием сама по себе).
Сигнал: пик D на w=12.857 (стоянки) или w=10 (деканы), выделяющийся из шумового
ландшафта остальных w (z-score по свипу). Плюс перестановочный нуль.
"""
import re, sys, math, random, collections, statistics
import numpy as np
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2026); np.random.seed(2026)

SRC=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ZL3b-n.txt"
locus=re.compile(r'^<(f[0-9]+[rv][0-9]?)\.(\d+[a-z]?)[,;]([@&+*=])(L)z>')

# знак: (фолио в порядке градусов, старт°, ширина°)
SIGNS=[
    (['f70v1','f71r'], 0, 30),    # Овен (тёмный + светлый)
    (['f71v','f72r1'], 30, 30),   # Телец
    (['f72r2'], 60, 30),          # Близнецы
    (['f72r3'], 90, 30),          # Рак
    (['f72v3'], 120, 30),         # Лев
    (['f72v2'], 150, 30),         # Дева
    (['f72v1'], 180, 30),         # Весы
    (['f73r'], 210, 30),          # Скорпион
    (['f73v'], 240, 30),          # Стрелец
    (['f70v2'], 330, 30),         # Рыбы
]

MULTI=sorted(['cth','ckh','cph','cfh','ch','sh','aiin','aiir','ain','air','iin','iir','in','eee','ee'],key=len,reverse=True)
def utok(w):
    out=[];i=0
    while i<len(w):
        for m in MULTI:
            if w.startswith(m,i): out.append(m);i+=len(m);break
        else: out.append(w[i]);i+=1
    return out

def strip(s):
    s=re.sub(r'<[^>]*>','',s); s=re.sub(r'\[([^\]:]*)(?::[^\]]*)?\]',r'\1',s)
    s=re.sub(r'\{[^}]*\}','',s); s=re.sub(r'@\d+;','?',s); return s

def load_rings():
    rings=collections.OrderedDict()
    for line in open(SRC,encoding='utf-8'):
        m=locus.match(line)
        if not m: continue
        txt=strip(line[m.end():]).replace(',','.')
        ws=[w for w in re.split(r'[.\s]+',txt.strip()) if w and '?' not in w]
        rings.setdefault(m.group(1),[]).extend(ws)
    return rings

def ed1(a,b):
    if a==b: return 0
    la,lb=len(a),len(b)
    if abs(la-lb)>1: return 2
    if la==lb: return sum(1 for x,y in zip(a,b) if x!=y)
    if la>lb: a,b=b,a
    i=j=0;sk=0
    while i<len(a) and j<len(b):
        if a[i]==b[j]: i+=1;j+=1
        else:
            sk+=1
            if sk>1: return 2
            j+=1
    return 1

def core(w):
    u=utok(w)
    return tuple(u[1:-1]) if len(u)>2 else tuple(u)

def build_sequence(rings):
    """[(deg, word, sign_idx)] по всей эклиптике"""
    seq=[]
    for si,(folios,start,width) in enumerate(SIGNS):
        ws=[]
        for fo in folios: ws.extend(rings.get(fo,[]))
        n=len(ws)
        for i,w in enumerate(ws):
            seq.append((start + width*(i+0.5)/n, w, si))
    return seq

def pair_data(seq, dmin=2.0, dmax=10.0):
    """пары внутри знака: (deg_i, deg_j, ddeg, sim_ed, sim_core, sim_pref)"""
    pairs=[]
    by_sign=collections.defaultdict(list)
    for d,w,s in seq: by_sign[s].append((d,w))
    for s,items in by_sign.items():
        for i in range(len(items)):
            for j in range(i+1,len(items)):
                di,wi=items[i]; dj,wj=items[j]
                dd=abs(dj-di)
                if dmin<=dd<=dmax:
                    se=1 if ed1(wi,wj)<=1 else 0
                    sc=1 if core(wi)==core(wj) else 0
                    ui,uj=utok(wi),utok(wj)
                    sp=1 if ui[0]==uj[0] else 0
                    pairs.append((di,dj,dd,se,sc,sp))
    return pairs

def D_of_width(pairs, w, n_phase=24, sim_idx=3):
    """max по фазе: страт. по бинам Δ° разность same-seg − cross-seg"""
    best=-9
    for pi in range(n_phase):
        phi=w*pi/n_phase
        same=collections.defaultdict(list); diff=collections.defaultdict(list)
        for di,dj,dd,se,sc,sp in pairs:
            sim=(se,sc,sp)[sim_idx-3]
            b=int(dd)  # бин по градусам
            if int((di+phi)//w)==int((dj+phi)//w): same[b].append(sim)
            else: diff[b].append(sim)
        num=0.0; den=0
        for b in set(same)&set(diff):
            k=min(len(same[b]),len(diff[b]))
            if k<5: continue
            num+=(statistics.mean(same[b])-statistics.mean(diff[b]))*k; den+=k
        if den>=30:
            v=num/den
            if v>best: best=v
    return best if best>-9 else float('nan')

def main():
    rings=load_rings()
    seq=build_sequence(rings)
    print(f"Всего меток в эклиптической последовательности: {len(seq)}")
    pairs=pair_data(seq)
    print(f"Пар внутри знаков (2..10°): {len(pairs)}")
    widths=np.arange(5.0, 20.01, 0.25)
    for sim_idx,simname in ((3,'ED<=1'),(4,'ядро=='),(5,'префикс==')):
        vals=[]
        for w in widths:
            vals.append(D_of_width(pairs, w, sim_idx=sim_idx))
        vals=np.array(vals)
        ok=~np.isnan(vals)
        mu=np.nanmean(vals); sd=np.nanstd(vals)
        def at(wt):
            i=int(np.argmin(np.abs(widths-wt))); return vals[i]
        d_man=at(12.857); d_dec=at(10.0); d_ctrl=at(15.0)
        z_man=(d_man-mu)/sd if sd else 0; z_dec=(d_dec-mu)/sd if sd else 0
        top=widths[np.nanargmax(vals)]
        print(f"\n--- метрика {simname} ---")
        print(f"  ландшафт свипа: mean={mu:.4f} sd={sd:.4f}, пик на w={top:.2f}° (D={np.nanmax(vals):.4f})")
        print(f"  СТОЯНКИ w=12.857°: D={d_man:.4f} (z={z_man:+.2f})")
        print(f"  ДЕКАНЫ  w=10.0°:   D={d_dec:.4f} (z={z_dec:+.2f})")
        print(f"  контроль w=15°:    D={d_ctrl:.4f}")
    # перестановочный нуль для лучшей метрики на 12.857: перемешать слова внутри знака
    print("\nПерестановочный нуль (слова перемешаны внутри знака, 200 тиражей), метрика ядро==, w=12.857:")
    by_sign=collections.defaultdict(list)
    for d,w,s in seq: by_sign[s].append((d,w))
    real=D_of_width(pairs, 12.857, sim_idx=4)
    nulls=[]
    for t in range(200):
        seq2=[]
        for s,items in by_sign.items():
            ds=[d for d,_ in items]; ws=[w for _,w in items]
            random.shuffle(ws)
            seq2.extend((d,w,s) for d,w in zip(ds,ws))
        nulls.append(D_of_width(pair_data(seq2), 12.857, sim_idx=4))
    nm=statistics.mean(nulls); nsd=statistics.pstdev(nulls)
    p=sum(1 for v in nulls if v>=real)/len(nulls)
    print(f"  РЕАЛ D={real:.4f} | нуль {nm:.4f}±{nsd:.4f} | p={p:.3f}")
    print("\nИнтерпретация: сигнал стоянок/деканов = пик z>3 на 12.857/10.0 И p<0.01 в нуле.")

if __name__=='__main__':
    main()
