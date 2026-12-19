# -*- coding: utf-8 -*-
"""
ТЕСТ ОДНОЧАСТНОСТИ КОДОВОЙ КНИГИ (последний исторический рычаг против номенклаторов).

Ранние номенклаторы (Мантуя 1401+) были ОДНОЧАСТНЫМИ: коды выдавались по порядку против
алфавитного списка слов. Взлом строился на этом: порядок кодов ~ порядок смыслов.
Если книга Войнича одночастна, основы, БЛИЗКИЕ ПО НАПИСАНИЮ, кодируют слова, близкие по
алфавиту, — включая морфологические семьи с ПОХОЖИМИ КОНТЕКСТАМИ. Сигнатура: корреляция
«орфографическая близость основ ↔ контекстная близость», тянущаяся дальше ED1
(ED1 объясним вариантами написания одного кода).

Контроли:
  P1 латынь сырая         — морфологические семьи (sanity детектора);
  P2 латынь → ОДНОЧАСТНАЯ книга (коды по порядку против алфавита) — прямой позитив;
  N  латынь → ДВУХЧАСТНАЯ книга (те же коды, случайное назначение)  — прямой негатив;
  V  Войнич (основы после снятия префикса/суффикса).
Конфаунды: контекст-профили крест-накрест (чётные/нечётные фолио) против само-цитирования;
Мантель со стратификацией перестановок по частотным полосам против частотного конфаунда.
"""
import re, os, sys, json, math, random, collections, unicodedata
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import morph
random.seed(3)

CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"
REF=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ref"
MULTI=['cth','ckh','cph','cfh','ch','sh']
def glyph_units(w):
    o=[];i=0
    while i<len(w):
        for m in MULTI:
            if w.startswith(m,i): o.append(m);i+=len(m);break
        else: o.append(w[i]);i+=1
    return o

def cosine(a,b):
    if not a or not b: return 0.0
    if len(a)>len(b): a,b=b,a
    num=sum(v*b.get(k,0) for k,v in a.items())
    da=math.sqrt(sum(v*v for v in a.values())); db=math.sqrt(sum(v*v for v in b.values()))
    return num/(da*db) if da and db else 0.0

def lev(a,b):
    prev=list(range(len(b)+1))
    for i,ca in enumerate(a,1):
        cur=[i]+[0]*len(b)
        for j,cb in enumerate(b,1):
            cur[j]=min(prev[j]+1,cur[j-1]+1,prev[j-1]+(ca!=cb))
        prev=cur
    return prev[-1]

def common_prefix(a,b):
    n=0
    for x,y in zip(a,b):
        if x==y: n+=1
        else: break
    return n

def ranks(v):
    n=len(v); s=sorted(range(n),key=lambda i:v[i]); r=[0.0]*n
    i=0
    while i<n:
        j=i
        while j+1<n and v[s[j+1]]==v[s[i]]: j+=1
        rr=(i+j)/2
        for k in range(i,j+1): r[s[k]]=rr
        i=j+1
    return r

def pearson(x,y):
    n=len(x); mx=sum(x)/n; my=sum(y)/n
    num=sum((a-mx)*(b-my) for a,b in zip(x,y))
    den=math.sqrt(sum((a-mx)**2 for a in x)*sum((b-my)**2 for b in y))
    return num/den if den else 0.0

def analyze(name, occ, key_units, nperm=200, minfreq=10, topn=350):
    """occ: (stem, chunk, left, right). Мантель: sim(контексты) ~ орфография, стратиф. перестановки."""
    freq=collections.Counter(s for s,_,_,_ in occ)
    stems=[s for s,c in freq.most_common() if c>=minfreq and len(key_units(s))>=2][:topn]
    S=set(stems); N=len(stems)
    profA={s:collections.Counter() for s in stems}
    profB={s:collections.Counter() for s in stems}
    for s,ch,l,r in occ:
        if s not in S: continue
        P=profA if ch%2==0 else profB
        if l: P[s][('L',l)]+=1
        if r: P[s][('R',r)]+=1
    U={s:key_units(s) for s in stems}
    pairs=[]; simv=[]; cpv=[]; edv=[]
    for i in range(N):
        for j in range(i+1,N):
            a,b=stems[i],stems[j]
            sim=0.5*(cosine(profA[a],profB[b])+cosine(profB[a],profA[b]))
            pairs.append((i,j)); simv.append(sim)
            cpv.append(common_prefix(U[a],U[b])); edv.append(-lev(U[a],U[b]))
    rs=ranks(simv)
    # value->средний ранг (мультимножество при перестановке меток сохраняется)
    def rankmap(v):
        rv=ranks(v); m=collections.defaultdict(list)
        for val,r in zip(v,rv): m[val].append(r)
        return {val:sum(rr)/len(rr) for val,rr in m.items()}
    pair_id={p:k for k,p in enumerate(pairs)}
    bands=collections.defaultdict(list)
    for i,s in enumerate(stems): bands[min(9,int(math.log2(freq[s])))].append(i)
    def mantel(orv):
        rm=rankmap(orv)
        ro=[rm[v] for v in orv]
        obs=pearson(rs,ro)
        nulls=[]
        for _ in range(nperm):
            p=list(range(N))
            for _,g in bands.items():
                gg=g[:]; random.shuffle(gg)
                for a,b in zip(g,gg): p[a]=b
            v=[rm[orv[pair_id[(p[i],p[j]) if p[i]<p[j] else (p[j],p[i])]]] for (i,j) in pairs]
            nulls.append(pearson(rs,v))
        mu=sum(nulls)/nperm; sd=math.sqrt(sum((x-mu)**2 for x in nulls)/nperm) or 1e-9
        return obs,(obs-mu)/sd
    r_cp,z_cp=mantel(cpv)
    r_ed,z_ed=mantel(edv)
    buck=collections.defaultdict(list)
    for k,(i,j) in enumerate(pairs):
        d=-edv[k]
        buck['ED1' if d==1 else 'ED2' if d==2 else 'ED3' if d==3 else 'ED4+'].append(simv[k])
    print(f"\n[{name}] основ: {N}, пар: {len(pairs)}")
    print(f"  Мантель: common-prefix rho={r_cp:+.3f} z={z_cp:+.1f} | edit-dist rho={r_ed:+.3f} z={z_ed:+.1f}")
    base=sum(buck['ED4+'])/len(buck['ED4+']) if buck['ED4+'] else 0
    for b in ['ED1','ED2','ED3','ED4+']:
        v=buck[b]
        if v: print(f"    контекст-сходство {b:5s}: {sum(v)/len(v):.4f} (n={len(v)})   [база ED4+={base:.4f}]")
    return z_cp,z_ed

# ---------------- источники ----------------
def voynich_occ():
    d=json.load(open(CORPUS,encoding='utf-8'))
    seen={}; occ=[]
    for ln in d['lines']:
        f=ln['folio']
        if f not in seen: seen[f]=len(seen)
        ch=seen[f]
        ws=[w for w in ln['words'] if '?' not in w and '*' not in w]
        st=[morph.segment(w)[1] for w in ws]
        for i,s in enumerate(st):
            if not s: continue
            l=st[i-1] if i>0 and st[i-1] else None
            r=st[i+1] if i<len(st)-1 and st[i+1] else None
            occ.append((s,ch,l,r))
    return occ

def latin_words():
    raw=open(os.path.join(REF,'latin.txt'),encoding='utf-8',errors='ignore').read()
    t=unicodedata.normalize('NFKD',raw.lower()); t=''.join(c for c in t if not unicodedata.combining(c))
    return re.findall(r'[a-z]+',t)

def occ_from_stream(ws, chunk=150):
    occ=[]
    for i,w in enumerate(ws):
        occ.append((w, i//chunk, ws[i-1] if i>0 else None, ws[i+1] if i<len(ws)-1 else None))
    return occ

CODE_AB='bcdfghklmnpqrstvxz'  # 18 «глифов»
def make_code(r):
    s=''
    for _ in range(4):
        s=CODE_AB[r%18]+s; r//=18
    return s

def codebook_occ(onepart=True):
    """Латынь, закодированная номенклатором: слово -> 4-глифный код.
    onepart: коды по порядку против АЛФАВИТНОГО списка слов (шаг 7 — имитация пропусков);
    иначе — случайное назначение тех же кодов (двухчастная книга)."""
    ws=latin_words()
    vocab=sorted(set(ws))
    if onepart:
        book={w:make_code(i*7) for i,w in enumerate(vocab)}
    else:
        rs=[i*7 for i in range(len(vocab))]; random.shuffle(rs)
        book={w:make_code(r) for w,r in zip(vocab,rs)}
    enc=[book[w] for w in ws]
    return occ_from_stream(enc)

def main():
    print("ТЕСТ ОДНОЧАСТНОСТИ КОДОВОЙ КНИГИ")
    print("(Мантель: орфографическая близость основ ↔ контекстная близость, крест-накрест)")
    analyze("P1 ЛАТЫНЬ сырая (морфология)", occ_from_stream(latin_words()), lambda s:tuple(s))
    analyze("P2 ОДНОЧАСТНАЯ книга (позитив)", codebook_occ(True), lambda s:tuple(s))
    analyze("N  ДВУХЧАСТНАЯ книга (негатив)", codebook_occ(False), lambda s:tuple(s))
    analyze("V  ВОЙНИЧ основы", voynich_occ(), lambda s:tuple(glyph_units(s)))

if __name__=='__main__':
    main()
