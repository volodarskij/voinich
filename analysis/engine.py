# -*- coding: utf-8 -*-
"""
КОМБИНАТОРНЫЙ ДВИЖОК: тысячи гипотез дешифровки с автоверификацией.
Перебор: reading-transform × segmentation × language × polyalphabet(K) × restarts.
Каждая гипотеза -> солвер (hill-climb) -> скор под LM языка.
Автофлаг: скор в пределах THRESH от само-скора языка => КАНДИДАТ (проверять насмерть).
Пишет ВСЕ результаты в engine_results.tsv и хиты в engine_HITS.txt инкрементально.
"""
import re, math, collections, os, random, json, itertools, time, sys
from verify_lang import clean, LM
from subsolver import tri_logp_avg
REF=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ref"
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"
OUTALL=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\engine_results.tsv"
OUTHIT=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\engine_HITS.txt"
THRESH=0.7   # хит: best_score > self_score - THRESH

random.seed(2024)
MULTI=['cth','ckh','cph','cfh','ch','sh']

def glyph_units(w):
    o=[];i=0
    while i<len(w):
        for m in MULTI:
            if w.startswith(m,i): o.append(m);i+=len(m);break
        else: o.append(w[i]);i+=1
    return o

# ---------- языки ----------
def load_langs(n=3):
    M={}
    for f in sorted(os.listdir(REF)):
        if not f.endswith('.txt'): continue
        raw=open(os.path.join(REF,f),encoding='utf-8',errors='ignore').read()
        c=clean(raw)
        if len(c)<80000: continue
        c=c[len(c)//10:len(c)//10+300000]
        M[f[:-4]]=(LM(c,n),c,tri_logp_avg(LM(c,n) if False else LM(c,n),c[:12000]))
    return M

# ---------- корпус Войнича: строки слов ----------
def load_lines():
    d=json.load(open(CORPUS,encoding='utf-8'))
    out=[]
    for ln in d['lines']:
        ws=[w for w in ln['words'] if '?' not in w and '*' not in w]
        if ws: out.append(ws)
    return out

# ---------- READING TRANSFORMS: строки слов -> список "слов" ----------
def T_identity(lines): return [w for ln in lines for w in ln]
def T_revword(lines): return [w[::-1] for ln in lines for w in ln]
def T_revlineorder(lines): return [w for ln in lines for w in ln[::-1]]
def T_even(lines): return [w for ln in lines for i,w in enumerate(ln) if i%2==0]
def T_odd(lines): return [w for ln in lines for i,w in enumerate(ln) if i%2==1]
def T_firstword(lines): return [ln[0] for ln in lines if ln]
def T_lastword(lines): return [ln[-1] for ln in lines if ln]
def T_dropfirstglyph(lines): return [w[1:] for ln in lines for w in ln if len(w)>1]
def T_droplastglyph(lines): return [w[:-1] for ln in lines for w in ln if len(w)>1]
def T_reverseall(lines):
    allw=[w for ln in lines for w in ln]; return allw[::-1]
def T_col(depth):
    def f(lines):
        out=[]
        for ln in lines:
            for j in range(depth):
                for w in ln:
                    if j<len(w): out.append(w[j])
            out.append('.')
        return ''.join(out).split('.')
    return f
def T_nospace(lines):
    """игнорировать словоделение: сплошной поток глифов, ресегментация по 5."""
    s=''.join(w for ln in lines for w in ln)
    return [s[i:i+5] for i in range(0,len(s),5)]
def T_mergepairs(lines):
    out=[]
    for ln in lines:
        for i in range(0,len(ln)-1,2): out.append(ln[i]+ln[i+1])
    return out
def T_offset(k):
    def f(lines):
        allw=[w for ln in lines for w in ln]; return allw[k:]+allw[:k]
    return f
def T_skip3(lines): return [w for ln in lines for i,w in enumerate(ln) if i%3==0]
def T_interleave2(lines):
    """две колонки: чётные слова потоком, затем нечётные (де-транспозиция)."""
    a=[w for ln in lines for i,w in enumerate(ln) if i%2==0]
    b=[w for ln in lines for i,w in enumerate(ln) if i%2==1]
    return a+b
TRANSFORMS={'identity':T_identity,'revword':T_revword,'revlineord':T_revlineorder,
    'even':T_even,'odd':T_odd,'firstword':T_firstword,'lastword':T_lastword,
    'dropG1':T_dropfirstglyph,'dropGL':T_droplastglyph,'reverseall':T_reverseall,
    'col2':T_col(2),'col3':T_col(3),'col4':T_col(4),
    'nospace5':T_nospace,'mergepairs':T_mergepairs,'skip3':T_skip3,
    'interleave2':T_interleave2,'offset7':T_offset(7),'offset31':T_offset(31)}

# ---------- SEGMENTATION: слова -> строка символов-шифров ----------
def seg_char(words):
    s=' '.join(words)
    fr=collections.Counter(s); keep=set(c for c,k in fr.items() if k>=40 and c!=' ')
    s=''.join(c if (c in keep or c==' ') else '' for c in s)
    return re.sub(r'\s+',' ',s)
def seg_unit(words):
    toks=[]
    for w in words:
        toks.append(''.join(chr(945+MULTI.index(u)) if u in MULTI else u for u in glyph_units(w)))
    s=' '.join(toks)
    fr=collections.Counter(s); keep=set(c for c,k in fr.items() if k>=40 and c!=' ')
    s=''.join(c if (c in keep or c==' ') else '' for c in s)
    return re.sub(r'\s+',' ',s)
SEGS={'char':seg_char,'unit':seg_unit}

# ---------- SOLVER: моно и полиалфавит ----------
def make_ngrams(text,n=3):
    c=collections.Counter()
    for i in range(len(text)-n+1): c[text[i:i+n]]+=1
    return c
def tri_lp(lm,g):
    return math.log2((lm.gram.get(g,0)+1)/(lm.ctx.get(g[:-1],0)+lm.V))

def solve_mono(text,lm,alpha,restarts,iters):
    ng=make_ngrams(text)
    def score(mp):
        tot=0;cnt=0
        for g,c in ng.items():
            pg=''.join(mp.get(ch,ch) for ch in g); tot+=tri_lp(lm,pg)*c; cnt+=c
        return tot/cnt if cnt else -99
    pool=list('abcdefghijklmnopqrstuvwxyz')
    best=-1e9;bestmp=None
    for r in range(restarts):
        pl=pool[:]; random.shuffle(pl)
        mp={' ':' '};
        for i,c in enumerate(alpha): mp[c]=pl[i%len(pl)]
        sc=score(mp)
        for _ in range(iters):
            a,b=random.sample(alpha,2); mp[a],mp[b]=mp[b],mp[a]
            n=score(mp)
            if n>sc: sc=n
            else: mp[a],mp[b]=mp[b],mp[a]
        if sc>best: best=sc;bestmp=mp
    return best,bestmp

def solve_poly(text,lm,alpha,K,restarts,iters,sample=9000):
    """Полиалфавит: символ на позиции i (без пробелов) шифруется алфавитом i%K.
    Совместный hill-climb K отображений, скор триграммный на recombined."""
    t=text[:sample]
    # индекс позиции без учёта пробелов
    idx=[]; p=0
    for ch in t:
        if ch==' ': idx.append(-1)
        else: idx.append(p%K); p+=1
    pool=list('abcdefghijklmnopqrstuvwxyz')
    def decode(maps):
        out=[]
        for ch,k in zip(t,idx):
            out.append(' ' if k<0 else maps[k].get(ch,ch))
        return ''.join(out)
    def score(maps):
        s=decode(maps); tot=0;cnt=0
        for i in range(len(s)-2):
            tot+=tri_lp(lm,s[i:i+3]);cnt+=1
        return tot/cnt if cnt else -99
    best=-1e9
    for r in range(restarts):
        maps=[]
        for _ in range(K):
            pl=pool[:]; random.shuffle(pl)
            maps.append({c:pl[i%len(pl)] for i,c in enumerate(alpha)})
        sc=score(maps)
        for _ in range(iters):
            k=random.randrange(K); a,b=random.sample(alpha,2)
            maps[k][a],maps[k][b]=maps[k][b],maps[k][a]
            n=score(maps)
            if n>sc: sc=n
            else: maps[k][a],maps[k][b]=maps[k][b],maps[k][a]
        if sc>best: best=sc
    return best,None

# ---------- ГЛАВНЫЙ ЦИКЛ ----------
def main():
    langs=load_langs()
    # автофильтр подделок
    eng=langs.get('english',[None])[0]
    valid={}
    for name,(lm,c,self_sc) in langs.items():
        if name!='english':
            e=tri_logp_avg(eng,c[:12000])
            if e>self_sc+0.15: continue
        valid[name]=(lm,c,self_sc)
    lines=load_lines()
    # RESUME: собрать уже посчитанные комбинации
    done=set()
    if os.path.exists(OUTALL):
        for ln in open(OUTALL,encoding='utf-8'):
            p=ln.rstrip('\n').split('\t')
            if len(p)==7 and p[0]!='score': done.add((p[3],p[4],p[5],p[6]))
    else:
        open(OUTALL,'w',encoding='utf-8').write("score\tself\tgap\ttransform\tseg\tlang\tK\n")
    if not os.path.exists(OUTHIT):
        open(OUTHIT,'w',encoding='utf-8').write("HITS (score within %.2f of language self-score)\n"%THRESH)
    count=len(done); hits=0; best_seen=(-1e9,'')
    Ks=[int(x) for x in os.environ.get('KS','1').split(',')]
    combos=list(itertools.product(TRANSFORMS.items(),SEGS.items(),valid.items(),Ks))
    random.shuffle(combos)
    print(f"Уже посчитано (resume): {len(done)}")
    print(f"Комбинаций (без рестартов): {len(combos)}; языков {len(valid)}: {list(valid)}")
    BUDGET=float(os.environ.get('TIME_BUDGET','500'))
    t0=time.time()
    for (tname,tf),(sname,sf),(lname,(lm,c,self_sc)),K in combos:
        if (tname,sname,lname,str(K)) in done: continue
        try:
            words=tf(lines)
            text=sf(words)
        except Exception as e:
            continue
        alpha=sorted(set(text)-{' '})
        if len(alpha)<5 or len(text)<3000: continue
        if K==1:
            sc,_=solve_mono(text[:18000],lm,alpha,restarts=1,iters=900)
        else:
            sc,_=solve_poly(text,lm,alpha,K,restarts=2,iters=1400)
        count+=1
        gap=sc-self_sc
        with open(OUTALL,'a',encoding='utf-8') as f:
            f.write(f"{sc:.3f}\t{self_sc:.3f}\t{gap:.3f}\t{tname}\t{sname}\t{lname}\t{K}\n")
        if sc>best_seen[0]: best_seen=(sc,f"{tname}/{sname}/{lname}/K{K} (self {self_sc:.2f})")
        if sc > self_sc - THRESH:
            hits+=1
            with open(OUTHIT,'a',encoding='utf-8') as f:
                f.write(f"HIT #{hits}: score {sc:.3f} vs self {self_sc:.3f} | "
                        f"{tname}/{sname}/{lname}/K{K}\n")
        if count%20==0:
            el=time.time()-t0
            print(f"[{count}] хитов={hits} лучший={best_seen[0]:.2f} "
                  f"({best_seen[1]}) t={el:.0f}s", flush=True)
        if time.time()-t0>BUDGET:
            print(f"[бюджет {BUDGET}s исчерпан на {count}] выход, resume в след. прогоне", flush=True)
            break
    print(f"ГОТОВО: {count} гипотез, {hits} хитов. Лучший: {best_seen[0]:.2f} {best_seen[1]}")
    print(f"Результаты: {OUTALL}; хиты: {OUTHIT}")

if __name__=='__main__':
    main()
