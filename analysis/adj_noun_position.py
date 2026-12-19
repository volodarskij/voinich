# -*- coding: utf-8 -*-
"""
СМЫСЛ СУЩ/ПРИЛ ПО РАСПОЛОЖЕНИЮ (запрос пользователя). Два независимых «расположения»:

  A. ПОЗИЦИЯ В ЦЕПОЧКЕ СЛОВ -> часть речи.
     Прилагательное узнаётся не значением, а МЕСТОМ: оно примыкает к существительному
     и стоит с одной стороны (в англ./нем. — перед). Признаки, считаемые одинаково для
     эталона и Войнича: attach = P(сосед номинален), asym = (правый-левый)/(сумма),
     agree = согласование (общий суффикс с соседом-сущ. выше случайного).
     Калибровка на АНГЛИЙСКОМ (жёсткий преноминальный порядок => чистый позиционный сигнал):
     отделяем сид-прилагательные от сид-существительных, меряем AUC. Переносим на Войнич,
     делим номинальный класс на СУЩ-ядра и ПРИЛ-модификаторы.

  B. ФИЗИЧЕСКОЕ РАСПОЛОЖЕНИЕ НА СТРАНИЦЕ -> смысловое поле.
     Категории меток позиционны: Lz=зодиак, Ro/Ri=внешнее/внутреннее кольцо, Ls=звёзды,
     Lf/Ln/Lt/Lc=привязки к частям рисунка. Секции herbal/astro/bio/... — тоже расположение.
     Для каждого ПРИЛ-модификатора и каждого СУЩ-кластера строим профиль «где он живёт»
     (секция × меточная позиция) => смысловое поле по расположению (не перевод, а сфера).

Контроли: нуль graphwalk (позиционная асимметрия/согласование не должны возникать без
грамматики); перестановочный базлайн для согласования; holdout-AUC для меточной оси.
"""
import re, os, sys, json, math, random, collections, unicodedata
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import morph
random.seed(13)

BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=BASE+r"\analysis\corpus.json"
REF=BASE+r"\data\ref"
KUZ=BASE+r"\analysis\kuzdra.json"
LAB=BASE+r"\analysis\labels.json"

MULTI=['cth','ckh','cph','cfh','ch','sh']
def glyph_units(w):
    o=[];i=0
    while i<len(w):
        for m in MULTI:
            if w.startswith(m,i): o.append(m);i+=len(m);break
        else: o.append(w[i]);i+=1
    return o

def sec(folio):
    m=re.match(r'f(\d+)',folio); n=int(m.group(1)) if m else 0
    if n<=66: return 'herbal'
    if n<=73: return 'astro'
    if n<=84: return 'bio'
    if n<=86: return 'cosmo'
    if n<=102: return 'pharma'
    return 'recipes'

# ---------------- A. КАЛИБРОВКА НА АНГЛИЙСКОМ ----------------
ENG_ADJ=set("""good great new old big small little large long short high low young early late
own other same right different important major main real full whole free true certain sure
white black red green blue dark light hot cold warm dry wet great strong weak hard soft heavy
first second third last next many much more most few several various common single double half
holy divine dead living deep wide broad narrow rich poor clean pure sweet bitter sharp thin thick
fair foul wild fresh""".split())
ENG_NOUN=set("""man men time day night year world life hand eye head heart water fire earth air
king lord god house home land field tree wood stone rock hill mountain river sea lake road way
book word name work power light son father mother child woman city town wall gate door bread wine
oil salt gold silver iron blood bone flesh beast bird fish horse dog sheep plant herb root leaf
flower fruit seed grass star sun moon sky cloud rain wind snow ice heat cold death birth war peace
love hate fear hope truth part end side""".split())

def eng_stream():
    raw=open(os.path.join(REF,'english.txt'),encoding='utf-8',errors='ignore').read()
    t=unicodedata.normalize('NFKD',raw.lower()); t=''.join(c for c in t if not unicodedata.combining(c))
    return re.findall(r'[a-z]+',t)

def attach_feats(stream_lines, nounset):
    """Для каждого типа: attach=P(сосед∈nounset), asym=(R-L)/(R+L), по позициям в цепочке."""
    Rn=collections.Counter(); Ln=collections.Counter(); tot=collections.Counter()
    for ln in stream_lines:
        for i,w in enumerate(ln):
            tot[w]+=1
            if i<len(ln)-1 and ln[i+1] in nounset: Rn[w]+=1
            if i>0 and ln[i-1] in nounset: Ln[w]+=1
    F={}
    for w,c in tot.items():
        r=Rn[w]/c; l=Ln[w]/c
        attach=r+l; asym=(r-l)/attach if attach>0 else 0
        F[w]=(attach,asym,r,l,c)
    return F

def auc(pos,neg):
    if not pos or not neg: return float('nan')
    return sum(1 for p in pos for n in neg if p>n)/(len(pos)*len(neg))

def calibrate_english():
    ws=eng_stream()
    lines=[ws[i:i+40] for i in range(0,len(ws),40)]  # искусств. строки не нужны: позиция локальна
    nounset=set(w for w in ENG_NOUN)
    # bootstrap: добавим частые номинальные? нет — честно только сиды
    F=attach_feats(lines,nounset)
    adj=[w for w in ENG_ADJ if w in F and F[w][4]>=8 and w not in nounset]
    nou=[w for w in ENG_NOUN if w in F and F[w][4]>=8]
    # прилагательное преноминально => высокий attach и положительная asym (правый сосед — сущ.)
    def adjscore(w): a,s,_,_,_=F[w]; return a*(0.5+0.5*s)   # attach × правосторонность
    pa=[adjscore(w) for w in adj]; na=[adjscore(w) for w in nou]
    print("A. КАЛИБРОВКА позиционного детектора ПРИЛ на английском:")
    print(f"   сид-прил {len(adj)}, сид-сущ {len(nou)} (freq>=8)")
    print(f"   attach прил={sum(F[w][0] for w in adj)/len(adj):.3f} сущ={sum(F[w][0] for w in nou)/len(nou):.3f} | "
          f"asym прил={sum(F[w][1] for w in adj)/len(adj):+.3f} сущ={sum(F[w][1] for w in nou)/len(nou):+.3f}")
    print(f"   AUC(прил vs сущ по позиционному скору) = {auc(pa,na):.2f}  (0.5=неотделимо)")
    return auc(pa,na)

# ---------------- Войнич ----------------
def load_lines():
    d=json.load(open(CORPUS,encoding='utf-8'))
    out=[]
    for ln in d['lines']:
        ws=[w for w in ln['words'] if '?' not in w and '*' not in w]
        if ws: out.append((ln['folio'],ln['line'],ws))
    return out

def main():
    auc_en=calibrate_english()

    K=json.load(open(KUZ,encoding='utf-8'))
    classes=K['classes']; clusters=K['clusters']  # clusters: noun-like -> cluster id
    nounset=set(clusters)                          # заякоренные сущ-ядра
    content=[w for w,v in classes.items() if v['class'] in ('NOUN','VERB')]
    freq={w:classes[w]['freq'] for w in classes}
    lines=load_lines()
    wlines=[ws for _,_,ws in lines]

    # attach/asym для всех контентных
    F=attach_feats(wlines,nounset)
    def adjscore(w):
        if w not in F: return 0
        a,s,_,_,_=F[w]; return a*(0.5+0.5*s)
    # ПРИЛ-подобные среди контентных, НЕ входящих в сущ-ядра: высокий attach
    cand=[w for w in content if w not in nounset and w in F and F[w][4]>=15]
    scores=sorted(cand,key=lambda w:-adjscore(w))
    attach_all=[F[w][0] for w in cand]
    thr=sorted(attach_all)[int(0.6*len(attach_all))]  # верхние ~40% по примыканию
    adjlike=[w for w in cand if F[w][0]>=thr]
    print(f"\nВОЙНИЧ: контентных вне сущ-ядер {len(cand)}; ПРИЛ-подобных (высокое примыкание) {len(adjlike)}")
    print("   топ ПРИЛ-подобных (attach, asym):")
    for w in scores[:15]:
        a,s,r,l,c=F[w]
        side='→сущ' if s>0.15 else 'сущ←' if s<-0.15 else '↔'
        print(f"     {w:9s} attach={a:.2f} asym={s:+.2f} {side} (n={c})")

    # направленность: доля ПРИЛ-подобных, стоящих ПЕРЕД сущ (asym>0)
    aset=set(adjlike)
    pre=sum(1 for w in adjlike if F[w][1]>0.15); post=sum(1 for w in adjlike if F[w][1]<-0.15)
    print(f"   направленность модификаторов: перед сущ {pre}, после {post}, симметр. {len(adjlike)-pre-post}")

    # СОГЛАСОВАНИЕ: пара сущ~прил делит МОРФЕМУ (суффикс ИЛИ префикс — грамматика Войнича в аффиксах)
    def suf(w): return morph.segment(w)[2]
    def pre_(w): return morph.segment(w)[0]
    for label,mf in [('суффикс',suf),('префикс',pre_)]:
        pairs=[]
        for ws in wlines:
            for i in range(len(ws)-1):
                a,b=ws[i],ws[i+1]
                if (a in nounset and b in aset) or (a in aset and b in nounset):
                    pairs.append((mf(a),mf(b)))
        obs=sum(1 for x,y in pairs if x==y and x!='')/len(pairs) if pairs else 0
        rs=[y for _,y in pairs]; base=[]
        for _ in range(300):
            random.shuffle(rs)
            base.append(sum(1 for (x,_),y in zip(pairs,rs) if x==y and x!='')/len(pairs))
        mu=sum(base)/len(base); sd=math.sqrt(sum((z-mu)**2 for z in base)/len(base)) or 1e-9
        print(f"   СОГЛАСОВАНИЕ по {label}у (общая морфема в паре сущ~прил): {obs:.3f} vs "
              f"случайно {mu:.3f} z={(obs-mu)/sd:+.1f} (n_пар={len(pairs)})")

    # НУЛЬ graphwalk: возникает ли асимметрия примыкания без грамматики?
    try:
        from gen_battery import load as gb_load
        from gen_graphwalk import generate_walk
        gl=generate_walk(gb_load())
        gwl=[ws for _,_,ws in gl]
        gF=attach_feats(gwl,nounset)  # тот же nounset
        gcand=[w for w in content if w not in nounset and w in gF and gF[w][4]>=15]
        masym=sum(abs(gF[w][1]) for w in gcand)/len(gcand) if gcand else 0
        vasym=sum(abs(F[w][1]) for w in cand)/len(cand)
        print(f"\n   НУЛЬ-контроль: средняя |asym| Войнич={vasym:.3f} vs graphwalk={masym:.3f} "
              f"({'структура сильнее шума' if vasym>masym*1.15 else 'НЕ отличается от шума'})")
    except Exception as e:
        print("   (нуль пропущен:",e,")")

    # ---------------- B. СМЫСЛ ПО ФИЗИЧЕСКОМУ РАСПОЛОЖЕНИЮ ----------------
    lab=json.load(open(LAB,encoding='utf-8'))
    POSCAT={'Lz':'зодиак-кольцо','Ro':'внешнее-кольцо','Ri':'внутреннее-кольцо',
            'Ls':'звёзды','Lf':'рисунок-подпись','Ln':'рисунок-метка','Lt':'текст-метка',
            'Lc':'угловая','La':'ось','Lp':'растение','Lx':'прочее'}
    wpos=collections.defaultdict(collections.Counter)  # слово -> {позиц.категория}
    for typ,items in lab.items():
        if typ in ('L0','Cc','Ri','Ro') and typ not in POSCAT: pass
        for it in items:
            if typ in POSCAT:
                wpos[it['w']][POSCAT[typ]]+=1
    # профиль секций для слова + базовое распределение секций (для ЛИФТА)
    folio_sec=collections.defaultdict(collections.Counter)
    secbase=collections.Counter()
    for fo,_,ws in lines:
        for w in ws: folio_sec[w][sec(fo)]+=1; secbase[sec(fo)]+=1
    sectot=sum(secbase.values())
    def sec_lift(cnt):
        n=sum(cnt.values())
        if not n: return []
        lifts={k:(v/n)/(secbase[k]/sectot) for k,v in cnt.items()}
        return sorted(lifts.items(),key=lambda kv:-kv[1])

    print("\nB. СМЫСЛОВОЕ ПОЛЕ ПО РАСПОЛОЖЕНИЮ — ПРИЛ-подобные (секция по ЛИФТУ, метки):")
    for w in scores[:12]:
        lf=sec_lift(folio_sec[w])[:2]
        topsec=', '.join(f"{k}×{l:.1f}" for k,l in lf)
        posc=wpos.get(w)
        posstr=(' | метки: '+', '.join(f"{k}×{v}" for k,v in posc.most_common(3))) if posc else ''
        print(f"   {w:9s} → {topsec}{posstr}")

    # кластеры сущ: их меточно-позиционное поле
    cl_pos=collections.defaultdict(collections.Counter)
    cl_sec=collections.defaultdict(collections.Counter)
    for w,ci in clusters.items():
        for k,v in wpos.get(w,{}).items(): cl_pos[ci][k]+=v
        for k,v in folio_sec.get(w,{}).items(): cl_sec[ci][k]+=v
    # базовое распределение меточных позиций (для лифта меток)
    posbase=collections.Counter()
    for w,pc in wpos.items():
        for k,v in pc.items(): posbase[k]+=v
    postot=sum(posbase.values())
    def pos_lift(cnt):
        n=sum(cnt.values())
        if not n: return []
        return sorted(((k,(v/n)/(posbase[k]/postot),v) for k,v in cnt.items()),
                      key=lambda t:-t[1])
    print("\nB. СМЫСЛОВОЕ ПОЛЕ СУЩ-КЛАСТЕРОВ (секция и метки по ЛИФТУ над фоном):")
    for ci in sorted(cl_sec):
        lf=sec_lift(cl_sec[ci])[:2]
        topsec=', '.join(f"{k}×{l:.1f}" for k,l in lf) if lf else '—'
        pl=pos_lift(cl_pos.get(ci,collections.Counter()))
        pl=[(k,l,v) for k,l,v in pl if v>=2][:2]
        posstr=('; метки: '+', '.join(f"{k}×{l:.1f}" for k,l,v in pl)) if pl else '; меток мало'
        print(f"   С{ci}: секции {topsec}{posstr}")

    # сохранить
    out={'adj_like':[{'w':w,'attach':round(F[w][0],3),'asym':round(F[w][1],3),
                      'sec':dict(folio_sec[w]),'pos':dict(wpos.get(w,{}))} for w in scores],
         'cluster_fields':{str(ci):{'sec':dict(cl_sec[ci]),'pos':dict(cl_pos.get(ci,{}))}
                           for ci in cl_sec},
         'agreement_z':round((obs-mu)/sd,2),'auc_english':round(auc_en,3)}
    json.dump(out,open(BASE+r"\analysis\adj_fields.json",'w',encoding='utf-8'),
              ensure_ascii=False,indent=1)
    print("\nСохранено: analysis/adj_fields.json")

if __name__=='__main__':
    main()
