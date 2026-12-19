# -*- coding: utf-8 -*-
"""
ГИПОТЕЗА ЛИНГВИСТА: пробелы Войнича — НЕ границы слов. Все пословные метрики считались
на кривых единицах. Тест: выкинуть пробелы, пере-сегментировать сырой поток писцовых
единиц НЕСУПЕРВИЗНО (unigram-EM / MDL, слепо к пробелам), сравнить метрики:
  (a) исходные пробелы | (b) выученная сегментация | (c) случайные границы (контроль длины).
Сигнал ПОЛОЖИТЕЛЬНЫЙ (пробелы врут, единицы крупнее): у (b) hapax падает (<50%), Ципф-голова
резче, взаимная инфо соседей растёт в языковой диапазон 0.2-0.44 — а у (c) нет.
Сигнал ОТРИЦАТЕЛЬНЫЙ: (b) не лучше (a) -> пробелы уже почти оптимальны.
"""
import os, sys, json, math, collections, random
try: sys.stdout.reconfigure(encoding='utf-8')
except Exception: pass
random.seed(2025)
BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=os.path.join(BASE,"analysis","corpus.json")
MULTI=sorted(['cth','ckh','cph','cfh','ch','sh','aiin','aiir','ain','air','iin','iir','in','eee','ee'],key=len,reverse=True)
EVA=set('oeaydiklrtnqshcpfmg')

def unit_tok(w):
    out=[];i=0
    while i<len(w):
        for m in MULTI:
            if w.startswith(m,i): out.append(m);i+=len(m);break
        else: out.append(w[i]);i+=1
    return out

def load_lines():
    d=json.load(open(CORPUS,encoding='utf-8'))
    lines=[]
    for ln in d['lines']:
        ws=[w for w in ln['words'] if all(c in EVA for c in w)]
        if ws: lines.append(ws)
    return lines

# ---------- unigram-EM сегментация потока единиц ----------
def viterbi(seq, logp, maxlen):
    n=len(seq); best=[-1e18]*(n+1); back=[0]*(n+1); best[0]=0.0
    for i in range(1,n+1):
        for l in range(1,min(maxlen,i)+1):
            piece=seq[i-l:i]; lp=logp.get(piece)
            if lp is None: continue
            s=best[i-l]+lp
            if s>best[i]: best[i]=s; back[i]=l
    # восстановить
    segs=[]; i=n
    while i>0:
        l=back[i] or 1; segs.append(seq[i-l:i]); i-=l
    return segs[::-1]

def train_unigram(streams, maxlen=6, iters=6, minc=5):
    # seed: все под-последовательности длины 1..maxlen с count>=minc + все одиночные единицы
    cnt=collections.Counter()
    for s in streams:
        for i in range(len(s)):
            for l in range(1,min(maxlen,len(s)-i)+1):
                cnt[s[i:i+l]]+=1
    units={s[i:i+1] for s in streams for i in range(len(s))}
    vocab={p for p,c in cnt.items() if c>=minc} | units
    logp={p: math.log(cnt[p]+1) for p in vocab}
    Z=math.log(sum(math.exp(v) for v in logp.values()))
    logp={p:v-Z for p,v in logp.items()}
    for it in range(iters):
        c=collections.Counter()
        for s in streams:
            for piece in viterbi(s, logp, maxlen): c[piece]+=1
        tot=sum(c.values())
        # сохранить одиночные единицы всегда (для покрытия)
        newv={p for p,v in c.items() if v>=2} | units
        logp={p: math.log((c[p] if p in c else 1))-math.log(tot) for p in newv}
    return logp, maxlen

def segment_all(streams, logp, maxlen):
    return [tuple(p) for s in streams for p in viterbi(s, logp, maxlen)]

# ---------- метрики на последовательности "слов" ----------
def metrics(words):
    n=len(words); types=set(words)
    tt=len(types)/n
    f=collections.Counter(words); hapax=sum(1 for v in f.values() if v==1)/len(f)
    lens=[len(w) for w in words]; ml=sum(lens)/n
    # Ципф
    ranks=sorted(f.values(),reverse=True)[:1000]
    xs=[math.log(i+1) for i in range(len(ranks))]; ys=[math.log(v) for v in ranks]
    k=len(xs); sx=sum(xs);sy=sum(ys);sxx=sum(x*x for x in xs);sxy=sum(x*y for x,y in zip(xs,ys))
    zipf=(k*sxy-sx*sy)/(k*sxx-sx*sx)
    # MI соседей (своя-шафл поправка)
    def H2(sq):
        bi=collections.Counter(zip(sq,sq[1:])); uni=collections.Counter(sq[:-1]); m=sum(bi.values())
        return -sum((cc/m)*math.log2(cc/uni[a]) for (a,b),cc in bi.items())
    base=H2(words); sh=list(words); random.shuffle(sh); dMI=H2(sh)-base
    return dict(TT=tt,hapax=hapax,meanlen=ml,zipf=zipf,dMI=dMI,ntok=n,ntyp=len(types))

def random_seg(streams, lendist):
    """случайные границы с распределением длин как у выученной."""
    out=[]
    for s in streams:
        i=0
        while i<len(s):
            L=random.choice(lendist); out.append(tuple(s[i:i+L])); i+=L
    return out

def main():
    lines=load_lines()
    streams=[tuple(u for w in ws for u in unit_tok(w)) for ws in lines]  # поток единиц без пробелов (по строкам)
    # (a) исходные пробелы: слова = как есть (в писцовых единицах)
    orig=[tuple(unit_tok(w)) for ws in lines for w in ws]
    print(f"Строк: {len(lines)}, единиц-поток: {sum(len(s) for s in streams)}")
    print("\nОбучаю несупервизную сегментацию (unigram-EM)...")
    logp,maxlen=train_unigram(streams)
    learned=segment_all(streams, logp, maxlen)
    lenlist=[len(w) for w in learned]
    rnd=random_seg(streams, lenlist)

    mo=metrics(orig); ml=metrics(learned); mr=metrics(rnd)
    print(f"\n{'сегментация':22s} {'токенов':>8} {'TT':>6} {'hapax':>7} {'длина':>6} {'Ципф':>6} {'ΔMI':>7}")
    print("-"*70)
    for name,m in [('(a) пробелы Войнича',mo),('(b) ВЫУЧЕННАЯ',ml),('(c) случайные границы',mr)]:
        print(f"{name:22s} {m['ntok']:8d} {m['TT']:6.3f} {m['hapax']:7.3f} {m['meanlen']:6.2f} {m['zipf']:6.2f} {m['dMI']:7.3f}")
    print("\nЧТЕНИЕ:")
    print(f"  hapax: пробелы {mo['hapax']:.2f} -> выученная {ml['hapax']:.2f} (язык ~0.4-0.5). Упал?")
    print(f"  ΔMI (порядок слов): пробелы {mo['dMI']:.3f} -> выученная {ml['dMI']:.3f} (язык 0.2-0.44). Вырос?")
    print(f"  Контроль (случайные границы) hapax {mr['hapax']:.2f}, ΔMI {mr['dMI']:.3f} — должен быть ХУЖЕ выученной.")
    print("  Если выученная СИЛЬНО лучше и пробелов, и случайных — пробелы врут, единицы крупнее.")
    # примеры выученных слов
    top=collections.Counter(learned).most_common(15)
    print("\nТоп выученных единиц:", ", ".join(''.join(w)+f'({c})' for w,c in top))

if __name__=='__main__':
    main()
