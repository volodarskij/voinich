# -*- coding: utf-8 -*-
"""
POS-ИНДУКЦИЯ «ГЛОКАЯ КУЗДРА»: грамматико-функциональное чтение без семантики.

Уровень притязаний (честный): НЕ «что слово значит», а «как слово себя ведёт»:
  СУЩ-подобное (контентное: взрывное, топичное, привязано к секциям),
  ГЛАГ-подобное (контентное, но ровнее по темам),
  СЛУЖ-подобное (частое, равномерное, всюдное).
Классификатор учится на ЛАТЫНИ (ручные списки сущ/глаг/служ) по признакам,
вычислимым ОДИНАКОВО для латыни и Войнича:
  f1 log-частота, f2 взрывность (Фано по окнам), f3 топикальность (JS по блокам),
  f4 разнообразие левых соседей, f5 разнообразие правых соседей.
Затем перенос на Войнич (z-нормировка внутри корпуса, ближайший центроид),
кластеризация СУЩ-подобных по контекстам, привязка кластеров к секциям,
глосс-рендер страниц. Плюс нуль-контроль: graphwalk через тот же классификатор.
"""
import re, os, sys, json, math, random, collections, unicodedata
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
random.seed(5)

CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"
REF=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ref"

def sec(folio):
    m=re.match(r'f(\d+)',folio); n=int(m.group(1)) if m else 0
    if n<=66: return 'herbal'
    if n<=73: return 'astro'
    if n<=84: return 'bio'
    if n<=86: return 'cosmo'
    if n<=102: return 'pharma'
    return 'recipes'

# ---------------- сид-списки латыни ----------------
LAT_FUNC=set("""et in non cum ad de qui quae quod sed si ut aut nec per ex super sub ante
post iam ergo enim autem quia quoniam sicut tamen atque apud pro contra inter dum ne quoque
etiam nam vel ita sic tunc ubi unde ibi hic haec hoc eius eorum illius se te me nos vos ego
tu ille illa illi ipse ipsa eum eam eos eas suo sua suis suum meo mea tuo tua nostro nostra
omnis omnes omnia omnium nihil quid quis quem cui a ab e o""".split())
LAT_VERB=set("""est sunt erat erant dixit dicit dicunt fecit facit faciunt venit veniet venerunt
dedit dabit dederunt habet habent habebat potest possunt poterat vult volunt videt vidit viderunt
audivit audient loquitur ait erit fuit fuerunt esse fieri dicens dicentes exiit intravit misit
vocavit respondit responderunt scripsit accepit tulit posuit stetit cecidit surrexit abiit
ascendit descendit reddet reddidit facta factum fecerunt scriptum dictum datum natus mortuus
vivit moritur manet manebit veniat faciat det dicat sit sint esset fuisset erunt habebit
comedit bibit crescit nascitur floret coquitur miscetur addit adde misce coque tere accipe
recipe fiat valet iuvat sanat curat purgat mundat calefacit""".split())
LAT_NOUN=set("""deus dei deo deum dominus domini domino dominum terra terrae terram aqua aquae
aquam rex regis regi regem filius filii filio filium homo hominis homini hominem homines dies
diem diei caelum caeli caelo mare maris mari domus populus populi populo verbum verbi verba
manus caput capitis pater patris patri patrem mater matris civitas civitatis urbs urbis mons
montis montes panis panem vinum vini vino oleum olei aqua herba herbae herbam herbis semen
seminis arbor arboris arbores radix radicis radices folia foliis flores florum floris fructus
corpus corporis sanguis sanguinis os ossa cor cordis anima animae spiritus lux lucis nox noctis
sol solis luna lunae stella stellae stellarum ignis ignem ventus venti lapis lapidis aurum auri
argentum ferrum sal mel lac ovum piscis avis bestia bestiae vita vitae mors mortis morbus morbi
febris dolor dolores medicus medicina virtus virtutis natura naturae species genus modus locus
loci tempus temporis annus anni mensis hora pars partis partes numerus nomen nomine causa res
rei opus operis via viae iter finis initium principium medium""".split())

# ---------------- признаки ----------------
def features(occ_stream, lines_of_types, minfreq=15, win=500, nblocks=12):
    """occ_stream: список типов по порядку; lines_of_types: список строк (списки типов).
    Возвращает {тип: (f1..f5)} для типов с freq>=minfreq."""
    N=len(occ_stream)
    freq=collections.Counter(occ_stream)
    types=[t for t,c in freq.items() if c>=minfreq]
    T=set(types)
    # окна для Фано и блоки для топикальности
    winid=[i//win for i in range(N)]
    nwin=winid[-1]+1
    blkid=[i*nblocks//N for i in range(N)]
    wc={t:collections.Counter() for t in types}
    bc={t:collections.Counter() for t in types}
    for i,t in enumerate(occ_stream):
        if t in T:
            wc[t][winid[i]]+=1; bc[t][blkid[i]]+=1
    lnb={t:set() for t in types}; rnb={t:set() for t in types}
    for ln in lines_of_types:
        for i,t in enumerate(ln):
            if t not in T: continue
            if i>0: lnb[t].add(ln[i-1])
            if i<len(ln)-1: rnb[t].add(ln[i+1])
    glob=collections.Counter(blkid)
    F={}
    for t in types:
        n=freq[t]
        cnts=[wc[t].get(w,0) for w in range(nwin)]
        mu=sum(cnts)/nwin
        fano=(sum((c-mu)**2 for c in cnts)/nwin)/mu if mu>0 else 0
        # JS( распределение слова по блокам, распределение корпуса )
        p=bc[t]; q=glob
        ks=set(p)|set(q); sp=sum(p.values()); sq=sum(q.values()); d=0.0
        for k in ks:
            a=p.get(k,0)/sp; b=q.get(k,0)/sq; m=(a+b)/2
            if a: d+=0.5*a*math.log2(a/m)
            if b: d+=0.5*b*math.log2(b/m)
        F[t]=(math.log10(n), fano, d, len(lnb[t])/n, len(rnb[t])/n)
    return F, freq

def zscore(F):
    ks=list(F); dim=len(next(iter(F.values())))
    mus=[]; sds=[]
    for j in range(dim):
        v=[F[k][j] for k in ks]; mu=sum(v)/len(v)
        sd=math.sqrt(sum((x-mu)**2 for x in v)/len(v)) or 1e-9
        mus.append(mu); sds.append(sd)
    return {k:tuple((F[k][j]-mus[j])/sds[j] for j in range(dim)) for k in ks}

def dist(a,b): return math.sqrt(sum((x-y)**2 for x,y in zip(a,b)))

def centroid(vs):
    n=len(vs); dim=len(vs[0])
    return tuple(sum(v[j] for v in vs)/n for j in range(dim))

# ---------------- латынь ----------------
def latin_stream():
    raw=open(os.path.join(REF,'latin.txt'),encoding='utf-8',errors='ignore').read()
    t=unicodedata.normalize('NFKD',raw.lower()); t=''.join(c for c in t if not unicodedata.combining(c))
    ws=re.findall(r'[a-z]+',t)
    lines=[ws[i:i+10] for i in range(0,len(ws),10)]
    return ws, lines

def calibrate():
    ws,lines=latin_stream()
    F,freq=features(ws,lines,minfreq=8,win=250)
    Z=zscore(F)
    seeds={'FUNC':[w for w in LAT_FUNC if w in Z],
           'VERB':[w for w in LAT_VERB if w in Z],
           'NOUN':[w for w in LAT_NOUN if w in Z]}
    print("КАЛИБРОВКА НА ЛАТЫНИ (сид-слова, найденные с freq>=8):",
          {k:len(v) for k,v in seeds.items()})
    # 2-класса: КОНТЕНТ (NOUN+VERB) vs СЛУЖ (FUNC), leave-one-out
    two={'CONT':seeds['NOUN']+seeds['VERB'],'FUNC':seeds['FUNC']}
    ok=collections.Counter(); tot=collections.Counter()
    for cls,wsd in two.items():
        for w in wsd:
            cents={c:centroid([Z[x] for x in v if x!=w]) for c,v in two.items()}
            pred=min(cents,key=lambda c:dist(Z[w],cents[c]))
            tot[cls]+=1; ok[cls]+=(pred==cls)
    for cls in ['CONT','FUNC']:
        print(f"  2-класса {cls}: LOO {ok[cls]}/{tot[cls]} = {100*ok[cls]/tot[cls]:.0f}%")
    # 3-класса LOO — для справки
    ok3=collections.Counter(); tot3=collections.Counter()
    for cls,wsd in seeds.items():
        for w in wsd:
            cents={c:centroid([Z[x] for x in v if x!=w]) for c,v in seeds.items()}
            pred=min(cents,key=lambda c:dist(Z[w],cents[c]))
            tot3[cls]+=1; ok3[cls]+=(pred==cls)
    print(f"  3-класса LOO (справочно): "+", ".join(
        f"{c} {100*ok3[c]/tot3[c]:.0f}%" for c in ['NOUN','VERB','FUNC']))
    # направление СУЩ->ГЛАГ в пространстве признаков (важно: взрывность/топичность)
    cn=centroid([Z[x] for x in seeds['NOUN']]); cv=centroid([Z[x] for x in seeds['VERB']])
    names=['logF','Fano','topicJS','Ldiv','Rdiv']
    print("  центроиды (z): NOUN "+" ".join(f"{n}={v:+.2f}" for n,v in zip(names,cn)))
    print("                 VERB "+" ".join(f"{n}={v:+.2f}" for n,v in zip(names,cv)))
    cents2={'CONT':centroid([Z[x] for x in two['CONT']]),'FUNC':centroid([Z[x] for x in two['FUNC']])}
    nv_axis=tuple(a-b for a,b in zip(cn,cv))   # проекция >0 => сущ-сторона
    nv_mid=sum(sum(a*b for a,b in zip(Z[x],nv_axis)) for x in seeds['NOUN']+seeds['VERB'])/len(seeds['NOUN']+seeds['VERB'])
    # точность оси на сидах
    okn=sum(1 for x in seeds['NOUN'] if sum(a*b for a,b in zip(Z[x],nv_axis))>nv_mid)
    okv=sum(1 for x in seeds['VERB'] if sum(a*b for a,b in zip(Z[x],nv_axis))<=nv_mid)
    print(f"  ось СУЩ<->ГЛАГ: верно {okn}/{len(seeds['NOUN'])} сущ, {okv}/{len(seeds['VERB'])} глаг")
    return cents2, nv_axis, nv_mid

# ---------------- Войнич ----------------
def voynich_stream():
    d=json.load(open(CORPUS,encoding='utf-8'))
    stream=[]; lines=[]; folio_of=[]
    for ln in d['lines']:
        ws=[w for w in ln['words'] if '?' not in w and '*' not in w]
        if not ws: continue
        lines.append(ws); stream.extend(ws); folio_of.extend([ln['folio']]*len(ws))
    return stream, lines, folio_of

def classify(cents, Z):
    out={}
    for t,z in Z.items():
        ds={c:dist(z,cents[c]) for c in cents}
        pred=min(ds,key=ds.get)
        s=sorted(ds.values())
        margin=(s[1]-s[0])/(s[1]+1e-9)   # уверенность 0..1
        out[t]=(pred,margin,ds)
    return out

def cluster_nouns(nouns, stream, lines, folio_of, simthr=0.25, maxk=12):
    S=set(nouns)
    prof={t:collections.Counter() for t in nouns}
    for ln in lines:
        for i,t in enumerate(ln):
            if t not in S: continue
            if i>0: prof[t][('L',ln[i-1])]+=1
            if i<len(ln)-1: prof[t][('R',ln[i+1])]+=1
    def cos(a,b):
        if not a or not b: return 0
        if len(a)>len(b): a,b=b,a
        num=sum(v*b.get(k,0) for k,v in a.items())
        da=math.sqrt(sum(v*v for v in a.values())); db=math.sqrt(sum(v*v for v in b.values()))
        return num/(da*db) if da and db else 0
    freq=collections.Counter(w for w in stream if w in S)
    order=[t for t,_ in freq.most_common()]
    clusters=[]
    assigned={}
    for t in order:
        best=None; bs=0
        for ci,c in enumerate(clusters):
            s=sum(cos(prof[t],prof[m]) for m in c[:6])/min(len(c),6)
            if s>bs: bs=s; best=ci
        if best is not None and bs>=simthr:
            clusters[best].append(t); assigned[t]=best
        elif len(clusters)<maxk:
            clusters.append([t]); assigned[t]=len(clusters)-1
        else:
            clusters[best if best is not None else 0].append(t)
            assigned[t]=best if best is not None else 0
    # секционная привязка кластеров
    secall=collections.Counter(sec(f) for f in folio_of)
    tots=sum(secall.values())
    info=[]
    for ci,c in enumerate(clusters):
        cs=collections.Counter()
        for w,f in zip(stream,folio_of):
            if assigned.get(w)==ci: cs[sec(f)]+=1
        n=sum(cs.values())
        lifts={s:(cs[s]/n)/(secall[s]/tots) for s in cs} if n else {}
        top=sorted(lifts.items(),key=lambda kv:-kv[1])[:2]
        info.append((ci,c,n,top))
    return assigned, info

def classify2(cents2, nv_axis, nv_mid, Z):
    """CONT/FUNC по центроидам; внутри CONT — ось сущ/глаг по проекции."""
    out={}
    for t,z in Z.items():
        dc=dist(z,cents2['CONT']); df=dist(z,cents2['FUNC'])
        if df<dc:
            out[t]=('FUNC',(dc-df)/(dc+df+1e-9))
        else:
            proj=sum(a*b for a,b in zip(z,nv_axis))
            out[t]=('NOUN' if proj>nv_mid else 'VERB',(df-dc)/(dc+df+1e-9))
    return out

def main():
    cents2, nv_axis, nv_mid = calibrate()

    stream, lines, folio_of = voynich_stream()
    F,freq=features(stream,lines,minfreq=15)
    Z=zscore(F)
    cls={t:(p,m,None) for t,(p,m) in classify2(cents2,nv_axis,nv_mid,Z).items()}
    byc=collections.defaultdict(list)
    for t,(p,m,_) in cls.items(): byc[p].append((freq[t],t,m))
    print(f"\nВОЙНИЧ: {len(Z)} типов freq>=15 классифицировано:")
    for c in ['NOUN','VERB','FUNC']:
        v=sorted(byc[c],reverse=True)
        toks=sum(f for f,_,_ in v)
        print(f"  {c}-подобных: {len(v)} типов ({toks} токенов). Топ: "
              +", ".join(f"{t}" for _,t,_ in v[:15]))
    print("\nНуль-контроль graphwalk (тот же классификатор):")
    try:
        from gen_battery import load as gb_load
        from gen_graphwalk import generate_walk
        gl=generate_walk(gb_load())
        gstream=[w for _,_,ws in gl for w in ws]
        glines=[ws for _,_,ws in gl]
        gF,gfreq=features(gstream,glines,minfreq=15)
        gZ=zscore(gF)
        gcls=classify2(cents2,nv_axis,nv_mid,gZ)
        gc=collections.Counter(p for p,_ in gcls.values())
        print(f"  распределение классов: {dict(gc)} (Войнич: "
              f"{ {c:len(byc[c]) for c in byc} })")
    except Exception as e:
        print("  (нуль-контроль пропущен:",e,")")

    # ---- МЕТОЧНАЯ ОСЬ существительности (войнич-внутренний якорь) ----
    # Метки объектов на рисунках почти наверняка номинальны. Проверяем на holdout,
    # отделимы ли «метко-способные» контентные типы от прочих распределительно.
    lab_raw=json.load(open(r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\labels.json",encoding='utf-8'))
    labelset=set(x['w'] for k,v in lab_raw.items() if k not in ('L0','Cc','Ro','Ri') for x in v)
    content=[t for t,(p,m,_) in cls.items() if p in ('NOUN','VERB')]
    lab_c=[t for t in content if t in labelset]
    non_c=[t for t in content if t not in labelset]
    random.shuffle(lab_c); random.shuffle(non_c)
    ha=lab_c[:len(lab_c)//2]; hb=lab_c[len(lab_c)//2:]
    na=non_c[:len(non_c)//2]; nb=non_c[len(non_c)//2:]
    cl_lab=centroid([Z[t] for t in ha]); cl_non=centroid([Z[t] for t in na])
    def scr(t): return dist(Z[t],cl_non)-dist(Z[t],cl_lab)   # больше => метко-подобнее
    pos=[scr(t) for t in hb]; neg=[scr(t) for t in nb]
    auc=sum(1 for p_ in pos for n_ in neg if p_>n_)/(len(pos)*len(neg)) if pos and neg else float('nan')
    print(f"\nМЕТОЧНАЯ ОСЬ: контентных типов {len(content)}, из них встречаются метками: {len(lab_c)} "
          f"({100*len(lab_c)/len(content):.0f}%)")
    print(f"  holdout-AUC (метко-способные vs прочие по признакам): {auc:.2f} "
          f"(0.5 = неотделимы, >0.65 = ось реальна)")
    cl_lab=centroid([Z[t] for t in lab_c]); cl_non=centroid([Z[t] for t in non_c])
    noun_like=[t for t in content if dist(Z[t],cl_lab)<dist(Z[t],cl_non) or t in labelset]
    verb_cand=[t for t in content if t not in set(noun_like)]
    fr=lambda ts:sum(freq[t] for t in ts)
    print(f"  => С-подобные (меточная сторона): {len(noun_like)} типов ({fr(noun_like)} ток.) | "
          f"Гк-кандидаты: {len(verb_cand)} типов ({fr(verb_cand)} ток.)")
    print(f"  Гк-топ: "+", ".join(sorted(verb_cand,key=lambda t:-freq[t])[:15]))

    nouns=sorted(noun_like,key=lambda t:-freq[t])
    assigned, info = cluster_nouns(nouns, stream, lines, folio_of)
    print("\nКЛАСТЕРЫ СУЩ-подобных (контекстные «пересечения смыслов») и их секции:")
    for ci,c,n,top in info:
        tl=", ".join(f"{s}×{l:.1f}" for s,l in top)
        print(f"  K{ci}: {len(c)} типов, {n} токенов | секции: {tl} | члены: {', '.join(c[:10])}")

    # глосс-рендер
    print("\nГЛОСС «ГЛОКАЯ КУЗДРА» (С=сущ-под., Г=глаг-под., Ф=служ., ·=редкое):")
    d=json.load(open(CORPUS,encoding='utf-8'))
    def gloss_page(folio, nlines=4):
        print(f"  --- {folio} ---")
        for ln in d['lines']:
            if ln['folio']!=folio or ln['line']>nlines: continue
            ws=[w for w in ln['words'] if '?' not in w and '*' not in w]
            gl=[]
            for w in ws:
                if w in cls:
                    p,m,_=cls[w]
                    if p=='FUNC': tag='Ф'
                    elif w in assigned: tag='С'+str(assigned[w])
                    else: tag='Гк'
                    gl.append(f"{w}[{tag}]")
                else: gl.append(f"{w}[·]")
            print("   ",' '.join(gl))
    gloss_page('f1r'); gloss_page('f78r')

    # сохранить разметку для отчёта
    out={'classes':{t:{'class':p,'margin':round(m,3),'freq':freq[t]} for t,(p,m,_) in cls.items()},
         'clusters':{t:assigned[t] for t in assigned},
         'cluster_info':[{'id':ci,'n_types':len(c),'n_tokens':n,
                          'sections':[[s,round(l,2)] for s,l in top],'members':c[:25]}
                         for ci,c,n,top in info]}
    with open(r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\kuzdra.json",'w',encoding='utf-8') as f:
        json.dump(out,f,ensure_ascii=False,indent=1)
    print("\nСохранено: analysis/kuzdra.json")

if __name__=='__main__':
    main()
