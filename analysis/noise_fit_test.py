# -*- coding: utf-8 -*-
"""
Эксперимент «ПОДБОР ПО СМЫСЛУ ИЗ ШУМА» (запрос: наберём ложного шума и подберём осмысленное).

Процедура-кандидат: берём выход декодера (латинообразный шум) и «чиним» каждое слово
до ближайшего НАСТОЯЩЕГО латинского слова (редакционное расстояние 1, потом 2).
Вопрос: отличает ли такая процедура осмысленный источник от бессмыслицы?

Дизайн (самоверифицирующийся):
  1. ЛАТЫНЬ            — потолок: настоящий текст (ожидаем ~100% и без починки).
  2. СЛУЧАЙНЫЙ ШУМ     — пол: равномерные буквы, длины как у Войнича.
  3. ТРИГРАММНЫЙ ШУМ   — «латинообразный» шум (как выход verbose_solve: nestre, retere...).
  4. ВОЙНИЧ-ДЕКОД      — реальный лучший декод (тиронианское разворачивание).
  5. ВОЙНИЧ-ПЕРЕМЕШАННЫЙ-ДЕКОД — глифы внутри слов перемешаны ДО декода:
     гарантированная бессмыслица той же статистики.
Если (4) и (5) чинятся одинаково — процедура производит «смысл» из словаря, а не из рукописи.

Метрики: % точных слов | % спасаемых ED<=1 | % спасаемых ED<=2 |
         среднее ЧИСЛО кандидатов на слово (неоднозначность) |
         оценка числа различных «осмысленных прочтений» 10-словной строки.
Поиск соседей: SymSpell (индекс делеций <=2) + проверка честного Левенштейна.
"""
import re, os, sys, json, math, random, collections, unicodedata, itertools
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
random.seed(11)

REF=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\data\ref"
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"
AZ='abcdefghijklmnopqrstuvwxyz'

# ---------------- словарь и частоты латыни ----------------
def latin_tokens():
    raw=open(os.path.join(REF,'latin.txt'),encoding='utf-8',errors='ignore').read()
    t=unicodedata.normalize('NFKD',raw.lower())
    t=''.join(c for c in t if not unicodedata.combining(c))
    return re.findall(r'[a-z]+',t)

def build_lexicon(minfreq=2):
    c=collections.Counter(latin_tokens())
    return {w:k for w,k in c.items() if k>=minfreq and len(w)>=2}

# ---------------- SymSpell: индекс делеций <=2 ----------------
def deletions(w, d=2):
    out={w}
    if d>=1:
        d1={w[:i]+w[i+1:] for i in range(len(w))}
        out|=d1
        if d>=2:
            for x in d1:
                out|={x[:i]+x[i+1:] for i in range(len(x))}
    return out

def build_index(lex):
    idx=collections.defaultdict(set)
    for w in lex:
        for k in deletions(w,2): idx[k].add(w)
    return idx

def lev_le(a,b,maxd=2):
    """Честный Левенштейн с отсечкой: возвращает расстояние или maxd+1."""
    if abs(len(a)-len(b))>maxd: return maxd+1
    prev=list(range(len(b)+1))
    for i,ca in enumerate(a,1):
        cur=[i]+[0]*len(b)
        rowmin=i
        for j,cb in enumerate(b,1):
            cur[j]=min(prev[j]+1, cur[j-1]+1, prev[j-1]+(ca!=cb))
            rowmin=min(rowmin,cur[j])
        if rowmin>maxd: return maxd+1
        prev=cur
    return prev[-1]

def neighbors(w, idx, maxd=2):
    cand=set()
    for k in deletions(w,maxd): cand|=idx.get(k,set())
    out={}
    for c in cand:
        d=lev_le(w,c,maxd)
        if d<=maxd: out[c]=d
    return out  # слово -> расстояние

# ---------------- кандидатные тексты ----------------
def voynich_tokens():
    d=json.load(open(CORPUS,encoding='utf-8'))
    return [w for ln in d['lines'] for w in ln['words'] if '?' not in w and '*' not in w]

MULTI=['cth','ckh','cph','cfh','ch','sh']
def glyph_units(w):
    o=[];i=0
    while i<len(w):
        for m in MULTI:
            if w.startswith(m,i): o.append(m);i+=len(m);break
        else: o.append(w[i]);i+=1
    return o

def decode_tironian(toks):
    from tironian import EXP, expand
    out=[re.sub(r'[^a-z]','',expand(w,EXP)) for w in toks]
    return [w for w in out if len(w)>=2]

def shuffle_glyphs(toks):
    out=[]
    for w in toks:
        u=glyph_units(w); random.shuffle(u); out.append(''.join(u))
    return out

def gen_random(lens, n):
    return [''.join(random.choice(AZ) for _ in range(random.choice(lens))) for _ in range(n)]

def gen_trigram_noise(n, lens):
    """Марковский генератор 3-го порядка по символам латыни (внутри слова)."""
    toks=latin_tokens()
    tri=collections.defaultdict(collections.Counter)
    for w in toks[:120000]:
        s='^^'+w+'$'
        for i in range(len(s)-2):
            tri[s[i:i+2]][s[i+2]]+=1
    def sample(ctx):
        c=tri.get(ctx)
        if not c: return '$'
        r=random.uniform(0,sum(c.values())); acc=0
        for ch,k in c.items():
            acc+=k
            if acc>=r: return ch
        return ch
    out=[]
    while len(out)<n:
        s='^^'
        while True:
            ch=sample(s[-2:])
            if ch=='$' or len(s)>14: break
            s+=ch
        w=s[2:]
        if len(w)>=2: out.append(w)
    return out

# ---------------- оценка одного текста ----------------
def evaluate(name, toks, lex, idx, sample=900):
    toks=[w for w in toks if len(w)>=2]
    random.shuffle(toks); toks=toks[:sample]
    exact=0; ed1=0; ed2=0; ncand=[]
    for w in toks:
        nb=neighbors(w,idx,2)
        d0=(w in lex)
        exact+=d0
        if d0 or any(d<=1 for d in nb.values()): ed1+=1
        if d0 or nb: ed2+=1
        ncand.append(len(nb))
    n=len(toks)
    mean_c=sum(ncand)/n
    med_c=sorted(ncand)[n//2]
    # число «осмысленных прочтений» строки из 10 слов (медианный кандидат^10)
    readings=(med_c if med_c>0 else 1)**10
    print(f"  {name:34s} точных {100*exact/n:5.1f}% | ED<=1 {100*ed1/n:5.1f}% | "
          f"ED<=2 {100*ed2/n:5.1f}% | кандидатов/слово: ср.{mean_c:5.1f} мед.{med_c:2d} | "
          f"прочтений 10-словной строки ~10^{math.log10(readings):.0f}")
    return ed2/n, mean_c

# ---------------- демонстрация неоднозначности на f1r ----------------
def demo_f1r(lex, idx):
    d=json.load(open(CORPUS,encoding='utf-8'))
    line=[ln for ln in d['lines'] if ln['folio']=='f1r' and ln['line']==1][0]['words']
    from tironian import EXP, expand
    dec=[re.sub(r'[^a-z]','',expand(w,EXP)) for w in line]
    print(f"\nДЕМО: f1r строка 1: {' '.join(line)}")
    print(f"декод (тирониан.):  {' '.join(dec)}")
    freq=build_lexicon(1)
    variants=[[],[],[]]
    for w in dec:
        nb=neighbors(w,idx,2)
        ranked=sorted(nb, key=lambda x:(-freq.get(x,0)))
        for vi in range(3):
            variants[vi].append(ranked[vi] if len(ranked)>vi else (ranked[0] if ranked else w.upper()))
    for vi,v in enumerate(variants,1):
        print(f"«перевод» #{vi}:      {' '.join(v)}")
    print("Все три состоят из НАСТОЯЩИХ латинских слов. Все три — равноправны. Ни один не проверяем.")

def main():
    print("Строю словарь латыни и индекс делеций (SymSpell, ED<=2)...")
    lex=build_lexicon()
    idx=build_index(lex)
    print(f"словарь: {len(lex)} типов | индекс: {len(idx)} ключей")

    vt=voynich_tokens()
    lens=[len(w) for w in vt]
    lat=latin_tokens()

    print("\n«ПОДБОР ПО СМЫСЛУ» = починка слова до ближайшего латинского (ED<=1 / ED<=2):")
    evaluate("ЛАТЫНЬ (настоящая, потолок)", lat[5000:60000], lex, idx)
    evaluate("СЛУЧАЙНЫЙ ШУМ (пол)", gen_random(lens,3000), lex, idx)
    evaluate("ТРИГРАММНЫЙ шум (латинообразный)", gen_trigram_noise(3000,lens), lex, idx)
    dec_real=decode_tironian(vt)
    evaluate("ВОЙНИЧ-ДЕКОД (тиронианский)", dec_real, lex, idx)
    dec_shuf=decode_tironian(shuffle_glyphs(vt))
    evaluate("ВОЙНИЧ-ПЕРЕМЕШАННЫЙ-декод", dec_shuf, lex, idx)

    demo_f1r(lex, idx)

if __name__=='__main__':
    main()
