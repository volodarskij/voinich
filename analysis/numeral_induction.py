# -*- coding: utf-8 -*-
"""
ИНДУКЦИЯ ЧИСЛИТЕЛЬНЫХ (куздра-уровень, мульти-семейная калибровка).

Идея (запрос): из всех частей речи числительные — лучший кандидат на индукцию без
семантики: маленький закрытый класс с УНИВЕРСАЛЬНОЙ поперёк семей дистрибуцией
(сочетаются с максимально разными существительными, низкая топичность при контентности,
повторяются в перечнях). Если детектор, обученный на N языках ЧУЖИХ семей, находит
числительные в отложенной семье (leave-one-family-out AUC) — перенос на Войнич осмыслен.

Честность:
- «единицы» (one/un/ein/jeden...) исключены из сидов: в европейских языках они
  грамматикализованы в артикль/местоимение и загрязняют класс;
- welsh.txt ОКАЗАЛСЯ английским текстом (Manual of Gardening) — выброшен;
- нуль-контроль: graphwalk через ту же ось — если хвост скора совпадает, «подпись
  числительности» воспроизводима порождением без смысла и кандидаты не доказательны.

Признаки (вычислимы одинаково в любом корпусе):
  f1 logF, f2 Фано-взрывность, f3 топичность JS, f4 разнообразие левых соседей/n,
  f5 разнообразие правых/n, f6 асимметрия (R-L), f7 повтор в строке (доля вхождений,
  где тип в строке >=2), f8 средн. log-частота левого соседа, f9 правого соседа.
"""
import re, os, sys, json, math, random, collections, unicodedata
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
random.seed(11)

BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
REF=os.path.join(BASE,'data','ref')
CORPUS=os.path.join(BASE,'analysis','corpus.json')
CAP=200_000   # токенов на референс-язык

FAMILY={'latin':'romance','italian':'romance','french':'romance','spanish':'romance',
        'portuguese':'romance','romanian':'romance',
        'english':'germanic','german':'germanic','norwegian':'germanic','swedish':'germanic',
        'czech':'slavic','polish':'slavic','croatian':'slavic',
        'finnish':'uralic'}

NUM={  # кардиналы 2+ (единицы исключены), с диакритикой и без
 'latin':"""duo duae duobus duabus duorum tres tria trium tribus quattuor quinque sex septem
   octo novem decem undecim duodecim quindecim viginti triginta quadraginta quinquaginta
   sexaginta septuaginta octoginta nonaginta centum ducenti ducentos ducentorum trecenti
   quadringenti quingenti sescenti mille milia milium milibus""",
 'italian':"""due tre quattro cinque sei sette otto nove dieci undici dodici tredici
   quattordici quindici sedici diciotto venti trenta quaranta cinquanta sessanta settanta
   ottanta novanta cento duecento trecento mille duemila tremila""",
 'french':"""deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze
   seize vingt trente quarante cinquante soixante cent cents mille""",
 'spanish':"""dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince
   veinte treinta cuarenta cincuenta sesenta setenta ochenta noventa cien ciento cientos mil""",
 'portuguese':"""dois duas tres três quatro cinco seis sete oito nove dez onze doze treze
   catorze quinze vinte trinta quarenta cinquenta sessenta setenta oitenta noventa cem cento mil""",
 'romanian':"""doi doua două trei patru cinci sase șase sapte șapte opt noua nouă zece
   doisprezece douasprezece douăsprezece cincisprezece douazeci douăzeci treizeci patruzeci
   cincizeci suta sută sute mie mii""",
 'english':"""two three four five six seven eight nine ten eleven twelve thirteen fourteen
   fifteen sixteen twenty thirty forty fifty sixty seventy eighty ninety hundred thousand""",
 'german':"""zwei zween zwo drei vier funf fünf sechs sieben acht neun zehn elf zwolf zwölf
   zwanzig dreissig dreißig vierzig funfzig fünfzig sechzig siebzig achtzig neunzig hundert tausend""",
 'norwegian':"""to tre fire fem seks sju syv atte åtte ni ti elleve tolv tretten fjorten femten
   seksten tjue tyve tretti forti femti seksti sytti atti åtti nitti hundre hundrede tusen tusinde""",
 'swedish':"""tva två tre fyra fem sex sju atta åtta nio tio elva tolv tretton fjorton femton
   sexton tjugo trettio fyrtio femtio sextio sjuttio attio åttio nittio hundra tusen""",
 'czech':"""dva dve dvě dvou dvema dvěma tri tři trech třech ctyri čtyři pet pět peti pěti
   sest šest sedm osm devet devět deset dvanact dvanáct dvacet tricet třicet padesat padesát
   sto stě tisic tisíc""",
 'polish':"""dwa dwie dwoch dwóch trzy trzech cztery czterech piec pięć pieciu pięciu szesc
   sześć siedem osiem dziewiec dziewięć dziesiec dziesięć dwanascie dwanaście dwadziescia
   dwadzieścia trzydziesci trzydzieści sto tysiac tysiąc tysiecy tysięcy""",
 'croatian':"""dva dvije tri cetiri četiri pet sest šest sedam osam devet deset dvanaest
   dvadeset trideset cetrdeset četrdeset pedeset sezdeset šezdeset sto stotina stotine
   tisuca tisuća tisucu tisuću hiljada""",
 'finnish':"""kaksi kahden kahta kolme kolmen kolmea nelja neljä neljan neljän viisi viiden
   viitta viittä kuusi kuuden seitseman seitsemän kahdeksan yhdeksan yhdeksän kymmenen
   kymmenta kymmentä sata sadan sataa sataa tuhat tuhannen tuhatta""",
}

def tokenize(path):
    raw=open(path,encoding='utf-8',errors='ignore').read().lower()
    ws=re.findall(r"[^\W\d_]+",raw,re.UNICODE)
    return ws[:CAP]

# ---------------- признаки ----------------
def features(stream, lines, minfreq=8, win=300, nblocks=12):
    N=len(stream)
    freq=collections.Counter(stream)
    types=[t for t,c in freq.items() if c>=minfreq]
    T=set(types)
    nwin=(N-1)//win+1
    blk=lambda i: i*nblocks//N
    wc={t:collections.Counter() for t in types}
    bc={t:collections.Counter() for t in types}
    for i,t in enumerate(stream):
        if t in T:
            wc[t][i//win]+=1; bc[t][blk(i)]+=1
    lnb={t:set() for t in types}; rnb={t:set() for t in types}
    lsum={t:0.0 for t in types}; rsum={t:0.0 for t in types}
    lcnt={t:0 for t in types}; rcnt={t:0 for t in types}
    rep={t:0 for t in types}
    for ln in lines:
        cnt=collections.Counter(ln)
        for i,t in enumerate(ln):
            if t not in T: continue
            if cnt[t]>=2: rep[t]+=1
            if i>0:
                lnb[t].add(ln[i-1]); lsum[t]+=math.log10(freq.get(ln[i-1],1)); lcnt[t]+=1
            if i<len(ln)-1:
                rnb[t].add(ln[i+1]); rsum[t]+=math.log10(freq.get(ln[i+1],1)); rcnt[t]+=1
    glob=collections.Counter(blk(i) for i in range(N))
    F={}
    for t in types:
        n=freq[t]
        cnts=wc[t]
        mu=n/nwin
        fano=(sum((c-mu)**2 for c in cnts.values())+(nwin-len(cnts))*mu*mu)/nwin/mu if mu>0 else 0
        p=bc[t]; q=glob
        sp=sum(p.values()); sq=sum(q.values()); d=0.0
        for k in set(p)|set(q):
            a=p.get(k,0)/sp; b=q.get(k,0)/sq; m=(a+b)/2
            if a: d+=0.5*a*math.log2(a/m)
            if b: d+=0.5*b*math.log2(b/m)
        ldiv=len(lnb[t])/n; rdiv=len(rnb[t])/n
        F[t]=(math.log10(n), fano, d, ldiv, rdiv, rdiv-ldiv, rep[t]/n,
              lsum[t]/lcnt[t] if lcnt[t] else 0, rsum[t]/rcnt[t] if rcnt[t] else 0)
    return F, freq

FEATNAMES=['logF','Fano','topicJS','Ldiv','Rdiv','asymRL','repLine','LnbF','RnbF']

def zscore(F):
    ks=list(F); dim=len(next(iter(F.values())))
    mus=[];sds=[]
    for j in range(dim):
        v=[F[k][j] for k in ks]; mu=sum(v)/len(v)
        sd=math.sqrt(sum((x-mu)**2 for x in v)/len(v)) or 1e-9
        mus.append(mu); sds.append(sd)
    return {k:tuple((F[k][j]-mus[j])/sds[j] for j in range(dim)) for k in ks}

def centroid(vs):
    n=len(vs); dim=len(vs[0])
    return tuple(sum(v[j] for v in vs)/n for j in range(dim))

def unit(v):
    n=math.sqrt(sum(x*x for x in v)) or 1e-9
    return tuple(x/n for x in v)

def dot(a,b): return sum(x*y for x,y in zip(a,b))

def auc(pos,neg):
    if not pos or not neg: return float('nan')
    gt=sum(1 for p in pos for n in neg if p>n)+0.5*sum(1 for p in pos for n in neg if p==n)
    return gt/(len(pos)*len(neg))

# ---------------- калибровка ----------------
def load_langs():
    data={}
    for lang in FAMILY:
        path=os.path.join(REF,lang+'.txt')
        if not os.path.exists(path): continue
        ws=tokenize(path)
        lines=[ws[i:i+10] for i in range(0,len(ws),10)]
        F,freq=features(ws,lines,minfreq=8)
        Z=zscore(F)
        seeds=[w for w in NUM[lang].split() if w in Z]
        data[lang]={'Z':Z,'seeds':seeds,'ntypes':len(Z),'ntok':len(ws)}
    return data

def lang_axis(d):
    S=set(d['seeds'])
    cn=centroid([d['Z'][w] for w in d['seeds']])
    cr=centroid([z for w,z in d['Z'].items() if w not in S])
    return unit(tuple(a-b for a,b in zip(cn,cr)))

def main():
    print("Загрузка 14 референс-языков (welsh исключён: файл оказался английским текстом)...")
    data=load_langs()
    axes={}
    print(f"{'язык':12s} {'семья':10s} {'типов':>6s} {'сид-числ':>8s} {'self-AUC':>8s}")
    for lang,d in data.items():
        if len(d['seeds'])<5:
            print(f"{lang:12s} {FAMILY[lang]:10s} {d['ntypes']:6d} {len(d['seeds']):8d}  <5 сидов, исключён")
            continue
        ax=lang_axis(d)
        axes[lang]=ax
        S=set(d['seeds'])
        pos=[dot(d['Z'][w],ax) for w in d['seeds']]
        neg=[dot(z,ax) for w,z in d['Z'].items() if w not in S]
        print(f"{lang:12s} {FAMILY[lang]:10s} {d['ntypes']:6d} {len(d['seeds']):8d} {auc(pos,neg):8.3f}")

    # LOLO: ось = среднее осей остальных языков; LOFO: остальных СЕМЕЙ
    print("\nПЕРЕНОС (AUC числительные vs все прочие типы на отложенном языке):")
    print(f"{'язык':12s} {'LOLO':>7s} {'LOFO':>7s}")
    lolo_all=[]; lofo_all=[]
    for lang in axes:
        d=data[lang]; S=set(d['seeds'])
        pos_w=d['seeds']; neg_w=[w for w in d['Z'] if w not in S]
        ax_lolo=unit(centroid([axes[o] for o in axes if o!=lang]))
        ax_lofo_src=[axes[o] for o in axes if FAMILY[o]!=FAMILY[lang]]
        ax_lofo=unit(centroid(ax_lofo_src)) if ax_lofo_src else None
        a1=auc([dot(d['Z'][w],ax_lolo) for w in pos_w],[dot(d['Z'][w],ax_lolo) for w in neg_w])
        a2=auc([dot(d['Z'][w],ax_lofo) for w in pos_w],[dot(d['Z'][w],ax_lofo) for w in neg_w]) if ax_lofo else float('nan')
        lolo_all.append(a1); lofo_all.append(a2)
        print(f"{lang:12s} {a1:7.3f} {a2:7.3f}")
    mlolo=sum(lolo_all)/len(lolo_all); mlofo=sum(x for x in lofo_all if x==x)/sum(1 for x in lofo_all if x==x)
    print(f"{'СРЕДНЕЕ':12s} {mlolo:7.3f} {mlofo:7.3f}")
    ax_global=unit(centroid(list(axes.values())))
    print("\nГлобальная ось числительности (веса признаков):")
    print("  "+"  ".join(f"{n}={v:+.2f}" for n,v in zip(FEATNAMES,ax_global)))

    verdict_transfer = mlofo>=0.70
    print(f"\nВЕРДИКТ ПЕРЕНОСА: LOFO={mlofo:.3f} → "
          +("ось переносится ПОПЕРЁК семей, применение к Войничу осмысленно"
            if verdict_transfer else
            "ось НЕ переносится поперёк семей (<0.70) — перенос на Войнич не обоснован"))

    # ---------------- Войнич ----------------
    d=json.load(open(CORPUS,encoding='utf-8'))
    stream=[]; lines=[]; folio_of=[]
    for ln in d['lines']:
        ws=[w for w in ln['words'] if '?' not in w and '*' not in w]
        if not ws: continue
        lines.append(ws); stream.extend(ws); folio_of.extend([ln['folio']]*len(ws))
    F,freq=features(stream,lines,minfreq=10)
    Z=zscore(F)
    score={t:dot(z,ax_global) for t,z in Z.items()}
    ranked=sorted(score.items(),key=lambda kv:-kv[1])

    # аннотации: куздра-класс, метка, топ-секция
    def sec(folio):
        m=re.match(r'f(\d+)',folio); n=int(m.group(1)) if m else 0
        if n<=66: return 'herbal'
        if n<=73: return 'astro'
        if n<=84: return 'bio'
        if n<=86: return 'cosmo'
        if n<=102: return 'pharma'
        return 'recipes'
    ku=json.load(open(os.path.join(BASE,'analysis','kuzdra.json'),encoding='utf-8'))
    kcls=ku.get('classes',{}); kclust=ku.get('clusters',{})
    lab_raw=json.load(open(os.path.join(BASE,'analysis','labels.json'),encoding='utf-8'))
    labelset=set(x['w'] for k,v in lab_raw.items() if k not in ('L0','Cc','Ro','Ri') for x in v)
    secall=collections.Counter(sec(f) for f in folio_of); tots=sum(secall.values())
    persec={}
    for w,f in zip(stream,folio_of):
        persec.setdefault(w,collections.Counter())[sec(f)]+=1
    def topsec(t):
        cs=persec.get(t,{})
        n=sum(cs.values())
        if not n: return '-'
        s,l=max(((s,(c/n)/(secall[s]/tots)) for s,c in cs.items()),key=lambda kv:kv[1])
        return f"{s}×{l:.1f}"
    def tag(t):
        c=kcls.get(t,{}).get('class')
        if c=='FUNC': return 'Ф'
        if c=='NOUN': return 'С'+str(kclust.get(t,'?'))
        if c=='VERB': return 'Гк'
        return '·'

    print(f"\nВОЙНИЧ: {len(Z)} типов freq>=10. Топ-30 по оси числительности:")
    print(f"{'слово':14s} {'скор':>6s} {'freq':>5s} {'класс':>6s} {'метка':>5s} {'топ-секция':>14s}")
    for t,s in ranked[:30]:
        print(f"{t:14s} {s:6.2f} {freq[t]:5d} {tag(t):>6s} {'да' if t in labelset else '':>5s} {topsec(t):>14s}")

    # ---------------- нуль-контроль graphwalk ----------------
    print("\nНуль-контроль graphwalk (та же ось):")
    try:
        from gen_battery import load as gb_load
        from gen_graphwalk import generate_walk
        gl_lines=gb_load()
        real_top30=sum(s for _,s in ranked[:30])/30
        real_q99=sorted(score.values())[int(0.99*len(score))]
        nulls=[]
        for r in range(5):
            gl=generate_walk(gl_lines)
            gstream=[w for _,_,ws in gl for w in ws]
            glines=[ws for _,_,ws in gl]
            gF,_=features(gstream,glines,minfreq=10)
            gZ=zscore(gF)
            gsc=sorted((dot(z,ax_global) for z in gZ.values()),reverse=True)
            nulls.append((sum(gsc[:30])/30, gsc[int(0.01*len(gsc))]))
        nm=sum(x[0] for x in nulls)/5; nsd=math.sqrt(sum((x[0]-nm)**2 for x in nulls)/5) or 1e-9
        z30=(real_top30-nm)/nsd
        print(f"  топ-30 средний скор: REAL={real_top30:.2f}, NULL={nm:.2f}±{nsd:.2f}, z={z30:+.1f}")
        print(f"  q99 скора: REAL={real_q99:.2f}, NULL={sum(x[1] for x in nulls)/5:.2f}")
        print("  |z|<3 → хвост «числительности» воспроизводим порождением без смысла (кандидаты не доказательны)")
    except Exception as e:
        print("  (пропущен:",e,")")

    out={'transfer':{'lolo':round(mlolo,3),'lofo':round(mlofo,3),'ok':verdict_transfer},
         'axis':{n:round(v,3) for n,v in zip(FEATNAMES,ax_global)},
         'candidates':[{'w':t,'score':round(s,3),'freq':freq[t],'kuzdra':tag(t),
                        'label':t in labelset,'topsec':topsec(t)} for t,s in ranked[:40]]}
    with open(os.path.join(BASE,'analysis','numeral_candidates.json'),'w',encoding='utf-8') as f:
        json.dump(out,f,ensure_ascii=False,indent=1)
    print("\nСохранено: analysis/numeral_candidates.json")

if __name__=='__main__':
    main()
