# -*- coding: utf-8 -*-
"""
РЕШАЮЩИЙ ЭКСПЕРИМЕНТ: смысл vs порождение.
Строим КОРРЕКТНЫЙ генератор само-цитирования (Timm-Schinner-подобный), совпадающий
по маргиналиям, пишущий последовательно по листам из ЛОКАЛЬНОГО окна недавних слов
(без всякого знания о теме/разделе). Прогоняем батарею статистик на:
  REAL (настоящий) | GEN (генератор, среднее по прогонам) | SHUF (случайное размещение).
Статистика, где REAL ≈ GEN  => объясняется порождением (НЕ смысл).
Статистика, где REAL заметно > и GEN, и SHUF => ОСТАТОК СМЫСЛА.
"""
import re, json, collections, random, math, statistics
random.seed(2025)
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"
GLYPHS='oeaydilkrtnqshcpfmg'

def sec(folio):
    m=re.match(r'f(\d+)',folio); n=int(m.group(1)) if m else 0
    if n<=66: return 'herbal'
    if n<=73: return 'astro'
    if n<=84: return 'bio'
    if n<=86: return 'cosmo'
    if n<=102: return 'pharma'
    return 'recipes'

def load():
    d=json.load(open(CORPUS,encoding='utf-8'))
    lines=[]
    for ln in d['lines']:
        ws=[w for w in ln['words'] if '?' not in w and '*' not in w]
        if ws: lines.append((ln['folio'],ln['lang'],ws))
    return lines

# ---------- генератор ----------
def edit(w, vocab):
    """правка со СНАПОМ к существующему слову: одна замена, затем притянуть к
    ближайшему реальному типу той же длины, если получилось — иначе оставить.
    Это держит TT низким и длину/энтропию как в оригинале."""
    if not w: return random.choice(list(vocab))
    i=random.randrange(len(w))
    cand=w[:i]+random.choice(GLYPHS)+w[i+1:]
    return cand if cand in vocab else w   # снап: принимаем правку только если это реальное слово

def free_edit(w):
    """свободная правка (создаёт новизну): одна замена без снапа."""
    if not w: return random.choice(GLYPHS)
    i=random.randrange(len(w)); return w[:i]+random.choice(GLYPHS)+w[i+1:]

def generate(lines, copy_p=0.45, snap_p=0.35, win=60):
    """три режима: дословная копия (copy_p) | снап-правка в словарь (snap_p) |
    свободная правка = новизна (остаток). free_p настраивает TT под реальный.
    НИКАКОГО знания о разделе/теме — только локальность."""
    from collections import deque
    real=[w for _,_,ws in lines for w in ws]
    vocab=set(real)
    window=deque(real[:win], maxlen=win)
    out=[]
    for fo,lang,ws in lines:
        gws=[]
        for _ in ws:
            base=random.choice(list(window)); r=random.random()
            if r<copy_p: nw=base
            elif r<copy_p+snap_p: nw=edit(base, vocab)
            else: nw=free_edit(base)              # новизна
            gws.append(nw); window.append(nw)
        out.append((fo,lang,gws))
    return out

# ---------- статистики ----------
def toks(lines): return [w for _,_,ws in lines for w in ws]
def h2(ts):
    t='.'.join(ts[:20000])+'.'; ctx=collections.Counter(); gr=collections.Counter()
    for i in range(len(t)-2): ctx[t[i:i+2]]+=1; gr[t[i:i+3]]+=1
    tot=sum(gr.values()); return -sum((c/tot)*math.log2(c/ctx[g[:2]]) for g,c in gr.items())
def TT(ts): return len(set(ts))/len(ts)
def hapax(ts): f=collections.Counter(ts); return sum(1 for c in f.values() if c==1)/len(f)
def meanlen(ts): return sum(len(w) for w in ts)/len(ts)
def adj_ed1(ts):
    hit=0
    for a,b in zip(ts,ts[1:]):
        if a==b: hit+=1
        elif abs(len(a)-len(b))<=1:
            if len(a)==len(b): hit+= sum(1 for x,y in zip(a,b) if x!=y)==1
            else:
                s,l=(a,b) if len(a)<len(b) else (b,a); i=j=sk=0; ok=True
                while i<len(s) and j<len(l):
                    if s[i]==l[j]: i+=1;j+=1
                    else:
                        sk+=1; j+=1
                        if sk>1: ok=False;break
                hit+= ok
    return hit/len(ts)
def js(p,q):
    keys=set(p)|set(q); tp=sum(p.values()); tq=sum(q.values())
    P={k:p.get(k,0)/tp for k in keys}; Q={k:q.get(k,0)/tq for k in keys}; M={k:(P[k]+Q[k])/2 for k in keys}
    kl=lambda a,b: sum(a[k]*math.log2(a[k]/b[k]) for k in keys if a[k]>0)
    return 0.5*kl(P,M)+0.5*kl(Q,M)
def secJS(lines):
    s=collections.defaultdict(list)
    for fo,_,ws in lines:
        for w in ws: s[sec(fo)].append(w)
    n=list(s); tot=0;c=0
    for i in range(len(n)):
        for j in range(i+1,len(n)):
            tot+=js(collections.Counter(s[n[i]]),collections.Counter(s[n[j]]));c+=1
    return tot/c
def burstiness(lines):
    rows=[(fo,w) for fo,_,ws in lines for w in ws]
    wf=collections.Counter(w for _,w in rows); wfol=collections.defaultdict(collections.Counter)
    for fo,w in rows: wfol[w][fo]+=1
    v=[wfol[w].most_common(1)[0][1]/c for w,c in wf.items() if 5<=c<=40]
    return statistics.mean(v) if v else 0
def laafu(lines):
    first=collections.Counter(); mid=collections.Counter(); nf=nm=0
    for fo,_,ws in lines:
        for i,w in enumerate(ws):
            g=w[0] if w else ''
            if i==0: first[g]+=1;nf+=1
            elif i<len(ws)-1: mid[g]+=1;nm+=1
    keys=set(first)|set(mid)
    return 0.5*sum(abs(first[k]/nf-mid[k]/nm) for k in keys)
def longrange(lines):
    """клампинг слов на дистанции: дисперсия межпозиционных интервалов, нормированная.
    Для частых КОНТЕНТНЫХ слов реальный текст 'бурстит' на масштабе документа."""
    ts=toks(lines); pos=collections.defaultdict(list)
    for i,w in enumerate(ts): pos[w].append(i)
    idx=[]
    for w,ps in pos.items():
        c=len(ps)
        if 8<=c<=60:
            gaps=[ps[k+1]-ps[k] for k in range(len(ps)-1)]
            m=statistics.mean(gaps); v=statistics.pvariance(gaps) if len(gaps)>1 else 0
            idx.append((v**0.5)/m if m else 0)     # коэффициент вариации интервалов (>1 = кластеризация)
    return statistics.mean(idx) if idx else 0

STATS=[('TT',TT),('hapax',hapax),('meanlen',meanlen),('h2',h2),
       ('adj_ED1',adj_ed1),('burstiness',None),('secJS',None),('laafu',None),('longrange',None)]

def compute(lines):
    ts=toks(lines)
    return dict(TT=TT(ts),hapax=hapax(ts),meanlen=meanlen(ts),h2=h2(ts),
                adj_ED1=adj_ed1(ts),burstiness=burstiness(lines),
                secJS=secJS(lines),laafu=laafu(lines),longrange=longrange(lines))

def shuffle(lines):
    allw=toks(lines); random.shuffle(allw); out=[];i=0
    for fo,lang,ws in lines:
        out.append((fo,lang,allw[i:i+len(ws)])); i+=len(ws)
    return out

def main():
    lines=load()
    real=compute(lines)
    gens=[compute(generate(lines)) for _ in range(5)]
    shufs=[compute(shuffle(lines)) for _ in range(5)]
    print("Признак      |   REAL  | GEN(само-цит.) | SHUF(случайн) | вердикт")
    print("-"*74)
    for k in ['TT','hapax','meanlen','h2','adj_ED1','burstiness','secJS','laafu','longrange']:
        rv=real[k]; g=[x[k] for x in gens]; s=[x[k] for x in shufs]
        gm=statistics.mean(g); gs=statistics.pstdev(g) or 1e-9
        sm=statistics.mean(s); ss=statistics.pstdev(s) or 1e-9
        zg=(rv-gm)/gs
        # вердикт: если REAL близок к GEN (|zg|<3) -> объяснено порождением;
        # если REAL сильно выше и GEN, и SHUF -> остаток смысла
        if abs(zg)<3: verd="≈GEN -> порождение объясняет"
        elif rv>gm and rv>sm: verd=f"ОСТАТОК (z_gen={zg:+.0f})"
        else: verd=f"расх. (z_gen={zg:+.0f})"
        print(f"  {k:10s} | {rv:7.3f} | {gm:7.3f}±{gs:5.3f} | {sm:6.3f}±{ss:5.3f} | {verd}")
    print("\nЧитать так: маргиналии (TT/hapax/len/h2) генератор обязан повторить (проверка честности).")
    print("Ключ — burstiness/secJS/longrange: если генератор их ВОСПРОИЗВОДИТ, 'смысл' не нужен.")

if __name__=='__main__':
    main()
