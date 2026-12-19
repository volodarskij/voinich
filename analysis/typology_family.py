# -*- coding: utf-8 -*-
"""
НАПРАВЛЕНИЕ B — НЕСКОЛЬКО ЯЗЫКОВЫХ ГРУПП ОДНОВРЕМЕННО (типологический отпечаток).

Раньше перебирали языки СОЛВЕРОМ (подстановка) — исчерпано, 0 хитов. Здесь другое:
не «дешифровать в язык X», а измерить ТИПОЛОГИЧЕСКИЙ профиль Войнича и сопоставить с
профилями языковых СЕМЕЙ. Признаки — типологически нагруженные, считаются одинаково всюду:
  funcratio  — доля токенов на топ-20 типов (аналитичность/служебность);
  TTR        — лексическое разнообразие;
  h2         — условная энтропия биграмм символов (предсказуемость);
  meanlen    — средняя длина слова;
  affixprod  — продуктивность аффиксов: среднее число разных суффиксов на основу;
  agreement  — согласование: доля соседних слов с общим 2-символьным окончанием сверх
               перемешанного базлайна (ВЫСОКОЕ => фузионный тип: латынь/слав.; НИЗКОЕ =>
               аналитический: англ./китайск.);
  modasym    — сторонность модификаторов.
Семьи: романские, германские, славянские, кельтские, уральские.
Вывод — НЕ «это язык X», а «типология Войнича ближе к семье Y / к аналитическому полюсу».
Честно: цель — сузить типологический класс, а не заявить перевод.
"""
import re, os, sys, json, math, random, collections, unicodedata
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
random.seed(31)

BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
REF=BASE+r"\data\ref"
CORPUS=BASE+r"\analysis\corpus.json"

FAMILY={'latin':'романские','italian':'романские','french':'романские','spanish':'романские',
        'portuguese':'романские','romanian':'романские',
        'german':'германские','english':'германские','swedish':'германские','norwegian':'германские',
        'polish':'славянские','czech':'славянские','croatian':'славянские',
        'welsh':'кельтские','finnish':'уральские'}

MULTI=['cth','ckh','cph','cfh','ch','sh']
def gunits(w):
    o=[];i=0
    while i<len(w):
        for m in MULTI:
            if w.startswith(m,i): o.append(m);i+=len(m);break
        else: o.append(w[i]);i+=1
    return o

def clean_words(raw):
    t=unicodedata.normalize('NFKD',raw.lower()); t=''.join(c for c in t if not unicodedata.combining(c))
    return re.findall(r'[a-z]+',t)

def h2_chars(words):
    s=' '.join(words)
    bi=collections.Counter(); uni=collections.Counter()
    for i in range(len(s)-1):
        uni[s[i]]+=1; bi[s[i:i+2]]+=1
    N=sum(bi.values()); H=0
    for g,c in bi.items():
        H-=c/N*math.log2(c/uni[g[0]])
    return H

def suffix_of(w,k=2): return w[-k:] if len(w)>=k+1 else ''
def stem_guess(w):
    # грубая основа: срезать типовые окончания длиной 1-3
    for L in (3,2,1):
        if len(w)>L+1: return w[:-L]
    return w

def affix_productivity(words):
    stem_suf=collections.defaultdict(set)
    for w in words:
        stem_suf[stem_guess(w)].add(suffix_of(w,2))
    vals=[len(s) for st,s in stem_suf.items() if len(st)>=2]
    return sum(vals)/len(vals) if vals else 0

def agreement(seq_lines, units_fn=None, tail=2):
    """Соседи с общим окончанием (tail симв.) сверх перемешанного базлайна -> z."""
    def tailof(w):
        u=w if units_fn is None else ''.join(units_fn(w))
        return u[-tail:] if len(u)>=tail+1 else ''
    pairs=[]
    for ws in seq_lines:
        for i in range(len(ws)-1):
            pairs.append((tailof(ws[i]),tailof(ws[i+1])))
    if len(pairs)<50: return 0.0
    obs=sum(1 for a,b in pairs if a and a==b)/len(pairs)
    rs=[b for _,b in pairs]; base=[]
    for _ in range(60):
        random.shuffle(rs)
        base.append(sum(1 for (a,_),b in zip(pairs,rs) if a and a==b)/len(pairs))
    mu=sum(base)/len(base); sd=math.sqrt(sum((x-mu)**2 for x in base)/len(base)) or 1e-9
    return (obs-mu)/sd

def funcratio(words, k=20):
    c=collections.Counter(words); tot=len(words)
    return sum(v for _,v in c.most_common(k))/tot

def fingerprint_lang(name):
    raw=open(os.path.join(REF,name+'.txt'),encoding='utf-8',errors='ignore').read()
    ws=clean_words(raw)
    if len(ws)<4000: return None
    ws=ws[:40000]
    lines=[ws[i:i+9] for i in range(0,len(ws),9)]
    c=collections.Counter(ws)
    return {'funcratio':funcratio(ws),'ttr':len(c)/len(ws),'h2':h2_chars(ws[:20000]),
            'meanlen':sum(len(w) for w in ws)/len(ws),'affixprod':affix_productivity(ws),
            'agreement':agreement(lines),'family':FAMILY.get(name,'?')}

def fingerprint_voynich():
    d=json.load(open(CORPUS,encoding='utf-8'))
    lines=[[w for w in ln['words'] if '?' not in w and '*' not in w] for ln in d['lines']]
    lines=[l for l in lines if l]
    ws=[w for l in lines for w in l]
    c=collections.Counter(ws)
    # h2 и длина — на глиф-единицах (честнее, чем на EVA-символах)
    def ustr(w): return ''.join(chr(945+MULTI.index(u)) if u in MULTI else u for u in gunits(w))
    uws=[ustr(w) for w in ws]
    return {'funcratio':funcratio(ws),'ttr':len(c)/len(ws),'h2':h2_chars(uws[:20000]),
            'meanlen':sum(len(gunits(w)) for w in ws)/len(ws),
            'affixprod':affix_productivity(ws),
            'agreement':agreement(lines,units_fn=gunits),'family':'ВОЙНИЧ'}

def main():
    langs={}
    for name in sorted(FAMILY):
        fp=fingerprint_lang(name)
        if fp: langs[name]=fp
    voy=fingerprint_voynich()
    feats=['funcratio','ttr','h2','meanlen','affixprod','agreement']
    # z-нормировка по языкам (без Войнича), затем расстояние
    mu={};sd={}
    for f in feats:
        v=[langs[l][f] for l in langs]; m=sum(v)/len(v)
        s=math.sqrt(sum((x-m)**2 for x in v)/len(v)) or 1e-9; mu[f]=m;sd[f]=s
    def zv(fp): return {f:(fp[f]-mu[f])/sd[f] for f in feats}
    zvoy=zv(voy)
    print("ТИПОЛОГИЧЕСКИЙ ОТПЕЧАТОК (сырые признаки):")
    print(f"  {'язык':12s} {'семья':11s} func  ttr   h2    len  affix agree")
    def row(name,fp):
        return (f"  {name:12s} {fp['family']:11s} {fp['funcratio']:.2f} {fp['ttr']:.2f} "
                f"{fp['h2']:.2f} {fp['meanlen']:.1f}  {fp['affixprod']:.2f}  {fp['agreement']:+.1f}")
    print(row('ВОЙНИЧ',voy))
    dists=[]
    for l in sorted(langs,key=lambda x:FAMILY[x]):
        zz=zv(langs[l]); dd=math.sqrt(sum((zvoy[f]-zz[f])**2 for f in feats))
        dists.append((dd,l))
    for l in [x[1] for x in sorted(dists,key=lambda t:(FAMILY[t[1]],t[1]))]:
        print(row(l,langs[l]))
    print("\nБЛИЗОСТЬ к Войничу (евклид по z-признакам, меньше=ближе):")
    for dd,l in sorted(dists):
        print(f"  {l:12s} {FAMILY[l]:11s} d={dd:.2f}")
    # по семьям
    fam=collections.defaultdict(list)
    for dd,l in dists: fam[FAMILY[l]].append(dd)
    print("\nПО СЕМЬЯМ (средняя близость):")
    for f,v in sorted(fam.items(),key=lambda kv:sum(kv[1])/len(kv[1])):
        print(f"  {f:11s} d̄={sum(v)/len(v):.2f}")
    # типологические полюса
    print("\nГДЕ ВОЙНИЧ ЭКСТРЕМАЛЕН (z сверх диапазона языков):")
    for f in feats:
        lo=min(langs[l][f] for l in langs); hi=max(langs[l][f] for l in langs)
        if voy[f]<lo or voy[f]>hi:
            side='НИЖЕ всех' if voy[f]<lo else 'ВЫШЕ всех'
            print(f"  {f}: Войнич={voy[f]:.2f} {side} (языки {lo:.2f}..{hi:.2f})  z={zvoy[f]:+.1f}")
    print("\nКЛЮЧ: agreement — фузионные семьи (романские/славянские) высоки; аналитические низки.")
    print("Позиция Войнича по agreement указывает типологический класс независимо от близости h2.")
    json.dump({'voynich':voy,'langs':langs,'dist':dict((l,round(d,3)) for d,l in dists)},
              open(BASE+r"\analysis\typology.json",'w',encoding='utf-8'),ensure_ascii=False,indent=1)
    print("\nСохранено: analysis/typology.json")

if __name__=='__main__':
    main()
