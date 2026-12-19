# -*- coding: utf-8 -*-
"""
НАПРАВЛЕНИЕ A — РАЗГОН «ПОЛЕЙ»: масштабируем смысл-по-расположению.

1. СЛОВАРЬ ПОЛЕЙ: каждому контентному типу — вектор поля
   (секция по лифту × меточная позиция × кластер × распространённое поле по контексту).
   Пропагация: слова, НИКОГДА не бывшие метками, получают поле по сходству контекста с
   мечеными словами (holdout-валидация уже дала AUC 0.73; здесь — полный словарь).

2. ПРОБА ПОРЯДКОВОСТИ (главный рычаг-крип): у зодиакальных меток есть УГОЛ (<!HH:MM>),
   т.е. физический порядок звёзд вокруг кольца. Если метки — счёт/последовательность
   (номера дней/градусов/звёзд), позиция оставляет морфологическую подпись:
     (a) соседи по углу делят основу/аффикс чаще случайного (локальный повтор счётчика);
     (b) монотонный дрейф аффикса/длины по углу (бегущий индекс);
     (c) редукция edit-distance между угловыми соседями.
   Нуль по построению: перемешать угловой порядок внутри каждой диаграммы.
   Это единственный смысловой класс (порядковые), оставляющий позиционную подпись —
   если он есть, это ЯКОРЬ.
"""
import re, os, sys, json, math, random, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import morph
random.seed(21)

BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=BASE+r"\analysis\corpus.json"
SRC=BASE+r"\data\ZL3b-n.txt"
KUZ=BASE+r"\analysis\kuzdra.json"

MULTI=['cth','ckh','cph','cfh','ch','sh']
def gunits(w):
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
def lev(a,b):
    prev=list(range(len(b)+1))
    for i,ca in enumerate(a,1):
        cur=[i]+[0]*len(b)
        for j,cb in enumerate(b,1):
            cur[j]=min(prev[j]+1,cur[j-1]+1,prev[j-1]+(ca!=cb))
        prev=cur
    return prev[-1]

# ---------------- 2. ПОРЯДКОВОСТЬ НА КОЛЬЦАХ ----------------
locus=re.compile(r'^<(f[0-9]+[rv][0-9]?)\.(\d+[a-z]?)[,;]([@&+*=])(L|C|R)([a-z0-9])>')
clock=re.compile(r'<!(\d{1,2}):(\d{2})>')

def strip(s):
    s=re.sub(r'<[^>]*>','',s)
    s=re.sub(r'\[([^\]:]*)(?::[^\]]*)?\]',r'\1',s)
    s=re.sub(r'\{[^}]*\}','',s)
    return s

def extract_ring_labels():
    """Возвращает {диаграмма: [(угол_град, слово), ...]} для меток с часовой позицией."""
    dia=collections.defaultdict(list)
    seqmap=collections.defaultdict(list)
    with open(SRC,encoding='utf-8') as f:
        for line in f:
            m=locus.match(line)
            if not m: continue
            folio,ln,pfx,kind,sub=m.groups()
            typ=kind+sub
            if typ not in ('Lz','Ro','Ri','Ls'): continue
            rest=line[m.end():]
            cm=clock.search(rest)
            txt=strip(rest).strip()
            words=[w for w in re.split(r'[.\s]+',txt) if w and '?' not in w and '*' not in w]
            if not words: continue
            w=words[0]  # первое слово метки = имя звезды/сектора
            key=(folio,typ)
            if cm:
                hh=int(cm.group(1))%12; mm=int(cm.group(2))
                ang=hh*30+mm*0.5
                dia[key].append((ang,w))
            else:
                seqmap[key].append((int(re.match(r'\d+',ln).group()),w))
    # диаграммы с углом — по углу; без угла, но с seq — по seq
    rings={}
    for k,v in dia.items():
        if len(v)>=8: rings[k]=[w for _,w in sorted(v)]
    for k,v in seqmap.items():
        if k not in rings and len(v)>=8: rings[k]=[w for _,w in sorted(v)]
    return rings

def ring_stats(seq):
    st=[morph.segment(w)[1] for w in seq]
    su=[morph.segment(w)[2] for w in seq]
    pr=[morph.segment(w)[0] for w in seq]
    n=len(seq)
    adj_share_stem=sum(1 for i in range(n-1) if st[i] and st[i]==st[i+1])/(n-1)
    adj_share_suf =sum(1 for i in range(n-1) if su[i] and su[i]==su[i+1])/(n-1)
    adj_ed=sum(lev(gunits(seq[i]),gunits(seq[i+1])) for i in range(n-1))/(n-1)
    return adj_share_stem, adj_share_suf, adj_ed, n

def ordinality_probe(rings, nperm=400):
    print("2. ПРОБА ПОРЯДКОВОСТИ на кольцах (метки по физическому углу):")
    print(f"   найдено колец-диаграмм (≥8 меток): {len(rings)}")
    tot_stem=[]; tot_suf=[]; tot_ed=[]; nulls_stem=[]; nulls_suf=[]; nulls_ed=[]
    per=[]
    for (folio,typ),seq in sorted(rings.items()):
        s0,s1,ed,n=ring_stats(seq)
        # нуль: перемешать порядок
        ns=[];nf=[];ne=[]
        for _ in range(nperm):
            sh=seq[:]; random.shuffle(sh)
            a,b,c,_=ring_stats(sh); ns.append(a);nf.append(b);ne.append(c)
        def z(obs,null,greater=True):
            mu=sum(null)/len(null); sd=math.sqrt(sum((x-mu)**2 for x in null)/len(null)) or 1e-9
            return (obs-mu)/sd
        per.append((folio,typ,n,z(s0,ns),z(s1,nf),-z(ed,ne)))
        tot_stem.append(s0-sum(ns)/len(ns)); tot_suf.append(s1-sum(nf)/len(nf)); tot_ed.append(sum(ne)/len(ne)-ed)
    per.sort(key=lambda t:-max(t[3],t[4],t[5]))
    print("   диаграмма        n | z(осн.повтор) z(суф.повтор) z(ED-редукция)")
    for folio,typ,n,zs,zf,ze in per[:12]:
        flag=' <== СИГНАЛ' if max(zs,zf,ze)>3 else ''
        print(f"   {folio:8s} {typ}  {n:3d} |   {zs:+5.1f}       {zf:+5.1f}       {ze:+5.1f}{flag}")
    import statistics
    print(f"   СВОДКА по всем кольцам: Δоснова={statistics.mean(tot_stem):+.3f} "
          f"Δсуффикс={statistics.mean(tot_suf):+.3f} ΔED={statistics.mean(tot_ed):+.3f} "
          f"(>0 = порядок несёт морфологию)")
    return per

# ---------------- 1. СЛОВАРЬ ПОЛЕЙ ----------------
def load_lines():
    d=json.load(open(CORPUS,encoding='utf-8'))
    return [(ln['folio'],[w for w in ln['words'] if '?' not in w and '*' not in w]) for ln in d['lines']]

def cos(a,b):
    if not a or not b: return 0
    if len(a)>len(b): a,b=b,a
    num=sum(v*b.get(k,0) for k,v in a.items())
    da=math.sqrt(sum(v*v for v in a.values())); db=math.sqrt(sum(v*v for v in b.values()))
    return num/(da*db) if da and db else 0

def field_dictionary(rings):
    K=json.load(open(KUZ,encoding='utf-8'))
    classes=K['classes']; clusters=K['clusters']
    lines=load_lines()
    # контекст-профили
    prof=collections.defaultdict(collections.Counter)
    secw=collections.defaultdict(collections.Counter); secbase=collections.Counter()
    freq=collections.Counter()
    for fo,ws in lines:
        for i,w in enumerate(ws):
            freq[w]+=1; secw[w][sec(fo)]+=1; secbase[sec(fo)]+=1
            if i>0: prof[w][('L',ws[i-1])]+=1
            if i<len(ws)-1: prof[w][('R',ws[i+1])]+=1
    sectot=sum(secbase.values())
    # поле по меткам: слова, стоящие на кольцах, — «якорные»
    ring_words=collections.Counter()
    for seq in rings.values():
        for w in seq: ring_words[w]+=1
    # кластерные центроиды контекста (поле распространяется по контексту)
    clcent={}
    byc=collections.defaultdict(list)
    for w,ci in clusters.items(): byc[ci].append(w)
    for ci,ws in byc.items():
        c=collections.Counter()
        for w in ws: c.update(prof[w])
        clcent[ci]=c
    def sec_lift(w):
        n=sum(secw[w].values());
        if not n: return ('—',0)
        lifts={k:(v/n)/(secbase[k]/sectot) for k,v in secw[w].items()}
        k=max(lifts,key=lifts.get); return (k,lifts[k])
    content=[w for w,v in classes.items() if v['class'] in ('NOUN','VERB') and freq[w]>=8]
    dic={}
    for w in content:
        # ближайший кластер по контексту (пропагация поля)
        best=None;bs=0
        for ci,c in clcent.items():
            s=cos(prof[w],c)
            if s>bs: bs=s;best=ci
        s,lift=sec_lift(w)
        dic[w]={'freq':freq[w],'class':classes[w]['class'],
                'section':s,'sec_lift':round(lift,2),
                'cluster':clusters.get(w,best),'propagated':w not in clusters,
                'ring_anchor':ring_words.get(w,0),'field_conf':round(bs,2)}
    json.dump(dic,open(BASE+r"\analysis\field_dictionary.json",'w',encoding='utf-8'),
              ensure_ascii=False,indent=1)
    prop=sum(1 for v in dic.values() if v['propagated'])
    anch=sum(1 for v in dic.values() if v['ring_anchor']>0)
    print(f"\n1. СЛОВАРЬ ПОЛЕЙ: {len(dic)} контентных типов "
          f"({prop} получили поле пропагацией по контексту, {anch} стоят на кольцах-якорях)")
    # сколько слов теперь имеют «поле» (секция-лифт>1.3 или кластер)
    strong=sum(1 for v in dic.values() if v['sec_lift']>1.3)
    print(f"   с выраженным секционным полем (лифт>1.3): {strong} типов")
    print("   пример записей словаря:")
    for w in sorted(content,key=lambda x:-freq[x])[:8]:
        v=dic[w]
        print(f"     {w:9s} [{v['class']}] секция {v['section']}×{v['sec_lift']} "
              f"кластер С{v['cluster']}{' (проп.)' if v['propagated'] else ''} "
              f"{'★кольцо' if v['ring_anchor'] else ''}")
    return dic

def main():
    rings=extract_ring_labels()
    per=ordinality_probe(rings)
    dic=field_dictionary(rings)
    print("\nГотово. Артефакты: field_dictionary.json")

if __name__=='__main__':
    main()
