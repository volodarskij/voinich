# -*- coding: utf-8 -*-
"""
ПОДПИСЬ ПОВТОРОВ (язык-инвариантный «структурный криб»): шифр прячет буквы, но НЕ прячет,
КАКИЕ слова повторяются, с каким шагом и в какой позиции. Значит жанр (литания/заговор/
рецепт/проза) опознаётся по СТРУКТУРЕ повторов, даже когда слова нечитаемы.

«Уходим на уровень выше текста»: считаем не морфологию слов, а дискурсивную решётку повторов
на последовательности ТОКЕНОВ (слова заменены на целочисленные id — работает одинаково для
Войнича и любого эталона):
  R1 reduplication   — доля w[i]==w[i+1] (немедленный повтор, «daiin daiin»)
  R2 anaphora        — доля пар соседних строк с общим ПЕРВЫМ словом
  R3 epistrophe      — доля пар соседних строк с общим ПОСЛЕДНИМ словом
  R4 local_repeat    — доля токенов, повторяющихся в окне ±8
  R5 refrain_peak    — максимум автокорреляции позиций самого частого биграма (рефрен с периодом)
  R6 type_reuse      — 1 - TTR (переиспользование словаря)
  R7 line_selfsim    — средн. доля общих слов у соседних строк (Жаккар)
Эти 7 чисел — «жанровый отпечаток». Сравниваем Войнич (по секциям) с эталонами и graphwalk-нулём.
Эталоны читаются из data/ref/genres/*.txt (по одному «стиху»/единице на строку). Файлы кладёт
ресёрч-агент; пока их нет — работают латынь-проза и нуль.
"""
import re, os, sys, json, math, collections, unicodedata
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,'analysis','corpus.json')
GENRES=os.path.join(BASE,'data','ref','genres')

def sec(folio):
    m=re.match(r'f(\d+)',folio); n=int(m.group(1)) if m else 0
    if n<=66: return 'herbal'
    if n<=73: return 'astro'
    if n<=84: return 'bio'
    if n<=86: return 'cosmo'
    if n<=102: return 'pharma'
    return 'recipes'

def to_ids(lines):
    """lines: список списков слов → список списков int-id + плоский поток."""
    voc={}; out=[]
    for ws in lines:
        row=[]
        for w in ws:
            row.append(voc.setdefault(w,len(voc)))
        out.append(row)
    flat=[t for row in out for t in row]
    return out, flat

def signature(lines):
    idlines,flat=to_ids(lines)
    N=len(flat)
    if N<50: return None
    # R1 reduplication
    r1=sum(1 for i in range(N-1) if flat[i]==flat[i+1])/(N-1)
    # R2 anaphora / R3 epistrophe
    pairs=[(idlines[i],idlines[i+1]) for i in range(len(idlines)-1) if idlines[i] and idlines[i+1]]
    r2=sum(1 for a,b in pairs if a[0]==b[0])/len(pairs) if pairs else 0
    r3=sum(1 for a,b in pairs if a[-1]==b[-1])/len(pairs) if pairs else 0
    # R4 local repeat in window ±8
    W=8; rep=0
    for i in range(N):
        lo=max(0,i-W); hi=min(N,i+W+1)
        if flat[i] in flat[lo:i]+flat[i+1:hi]: rep+=1
    r4=rep/N
    # R5 refrain peak: автокорреляция позиций самого частого биграма
    bg=collections.Counter((flat[i],flat[i+1]) for i in range(N-1))
    top=bg.most_common(1)[0][0] if bg else None
    positions=[i for i in range(N-1) if (flat[i],flat[i+1])==top]
    r5=0
    if len(positions)>=4:
        gaps=[positions[k+1]-positions[k] for k in range(len(positions)-1)]
        # регулярность рефрена: 1 - нормир.дисперсия зазоров (1=идеально периодичный)
        mg=sum(gaps)/len(gaps); var=sum((g-mg)**2 for g in gaps)/len(gaps)
        r5=max(0,1-math.sqrt(var)/mg) if mg else 0
    # R6 type reuse
    r6=1-len(set(flat))/N
    # R7 line self-sim (Жаккар соседних строк)
    js=[]
    for a,b in pairs:
        sa,sb=set(a),set(b)
        if sa|sb: js.append(len(sa&sb)/len(sa|sb))
    r7=sum(js)/len(js) if js else 0
    return {'redup':r1,'anaphora':r2,'epistrophe':r3,'local_rep':r4,
            'refrain':r5,'type_reuse':r6,'line_selfsim':r7,'N':N}

def voynich_lines(section=None):
    d=json.load(open(CORPUS,encoding='utf-8'))
    out=[]
    for ln in d['lines']:
        if section and sec(ln['folio'])!=section: continue
        ws=[w for w in ln['words'] if '?' not in w and '*' not in w]
        if ws: out.append(ws)
    return out

def latin_lines(nlines=600):
    raw=open(os.path.join(BASE,'data','ref','latin.txt'),encoding='utf-8',errors='ignore').read()
    t=unicodedata.normalize('NFKD',raw.lower()); t=''.join(c for c in t if not unicodedata.combining(c))
    ws=re.findall(r'[a-z]+',t)
    # «строки» ~ по 8 слов (эмуляция строк рукописи)
    return [ws[i:i+8] for i in range(0,min(len(ws),nlines*8),8)]

def graphwalk_lines():
    """Валидированный нуль само-цитирования (генератор Тимма из gen_battery), НЕ сырой graphwalk
    (тот схлопывается в один токен). Возвращает строки как списки слов."""
    from gen_battery import load as gb_load, generate
    gl=generate(gb_load())
    return [ws for _,_,ws in gl if ws]

def load_genre_files():
    out={}
    if os.path.isdir(GENRES):
        for fn in sorted(os.listdir(GENRES)):
            if not fn.endswith('.txt'): continue
            path=os.path.join(GENRES,fn)
            raw=open(path,encoding='utf-8',errors='ignore').read().lower()
            lines=[re.findall(r'[a-zà-ÿ]+',ln) for ln in raw.splitlines()]
            lines=[l for l in lines if l]
            if sum(len(l) for l in lines)>=50:
                out[fn[:-4]]=lines
    return out

FEATS=['redup','anaphora','epistrophe','local_rep','refrain','type_reuse','line_selfsim']

def main():
    corpora=collections.OrderedDict()
    corpora['VOY-all']=voynich_lines()
    for s in ['herbal','bio','cosmo','pharma','recipes','astro']:
        corpora['VOY-'+s]=voynich_lines(s)
    corpora['latin-prose']=latin_lines()
    try: corpora['graphwalk-NULL']=graphwalk_lines()
    except Exception as e: print("graphwalk skipped:",e)
    for name,lines in load_genre_files().items():
        corpora['GENRE-'+name]=lines

    print("ПОДПИСЬ ПОВТОРОВ (жанровый отпечаток; шифр её не прячет):\n")
    hdr=f"{'корпус':20s} " + " ".join(f"{f[:7]:>8s}" for f in FEATS) + f" {'N':>6s}"
    print(hdr); print("-"*len(hdr))
    sigs={}
    for name,lines in corpora.items():
        s=signature(lines)
        if not s: continue
        sigs[name]=s
        print(f"{name:20s} " + " ".join(f"{s[f]:8.3f}" for f in FEATS) + f" {s['N']:6d}")

    # расстояние Войнича до эталонов по z-нормир. признакам
    ref=[k for k in sigs if k.startswith('latin') or k.startswith('GENRE') or k=='graphwalk-NULL']
    if ref:
        mus={f:sum(sigs[k][f] for k in sigs)/len(sigs) for f in FEATS}
        sds={f:(sum((sigs[k][f]-mus[f])**2 for k in sigs)/len(sigs))**0.5 or 1e-9 for f in FEATS}
        def z(k): return {f:(sigs[k][f]-mus[f])/sds[f] for f in FEATS}
        va=z('VOY-all')
        print("\nБлизость VOY-all к эталонам (евклид по z-подписи, меньше=ближе):")
        ds=[]
        for k in ref:
            zk=z(k); d=math.sqrt(sum((va[f]-zk[f])**2 for f in FEATS)); ds.append((d,k))
        for d,k in sorted(ds):
            print(f"  {k:22s} d={d:.2f}")
        print("\nЧТЕНИЕ: если Войнич БЛИЖЕ к конкретному жанру, чем к латыни-прозе И чем к graphwalk-нулю —")
        print("структура повторов указывает жанр (внешний корпус этого жанра станет массовым слот-якорем).")
        print("Если ближе всего к graphwalk — повторность = само-цитирование, жанрового сигнала нет.")

    json.dump(sigs,open(os.path.join(BASE,'analysis','repetition_signature.json'),'w',encoding='utf-8'),
              ensure_ascii=False,indent=1)
    print("\nСохранено: analysis/repetition_signature.json")
    if not os.path.isdir(GENRES):
        print(f"\n[!] Папки эталонов {GENRES} нет — жду тексты литаний/заговоров от ресёрч-агента,")
        print("    затем перезапуск подставит их в сравнение.")

if __name__=='__main__':
    main()
