# -*- coding: utf-8 -*-
"""
НИТЬ ПИСЦОВ: одна ли кодовая система у 5 рук (ZL $H ~ писцы Дэвис)?

Дедуктивная вилка:
  (а) КОД един между руками (словарь/морфология неотличимы от split-half одной руки),
      а ПРИВЫЧКИ (LAAFU, само-цитирование, длина строки) различаются
      -> система передавалась между людьми => внешний носитель системы (ключ/правила)
         существовал ФИЗИЧЕСКИ; против «глоссолалии одиночки».
  (б) КОД различается между руками сильнее шума -> у каждого писца свой вариант системы
      (несколько ключей/свободная импровизация).
  (в) И код, и привычки идентичны -> текст мог копироваться с одного черновика.

Контроль регистра: сравниваем руки ВНУТРИ языка Карриера B (руки 2,3,5)
и внутри A (рука 1 vs A-часть руки 3). Шумовой пол: два непересекающихся
подсэмпла ОДНОЙ руки той же величины (бутстрэп).
"""
import json, collections, math, random, statistics

random.seed(42)
CORP = r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"

d = json.load(open(CORP, encoding='utf-8'))
folio_meta = d['folios']

def clean(ws): return [w for w in ws if w and '?' not in w and '*' not in w]

# lines по (hand, lang)
groups = collections.defaultdict(list)   # (hand,lang) -> list of word-lists (строки)
for ln in d['lines']:
    fm = folio_meta.get(ln['folio'], {})
    h, L = fm.get('hand'), ln['lang']
    ws = clean(ln['words'])
    if h and ws:
        groups[(h, L)].append(ws)

def toks(lines): return [w for ws in lines for w in ws]

# ---------------- дистрибуции кода ----------------
def dist_word(ts):   return collections.Counter(ts)
def dist_suf2(ts):   return collections.Counter(w[-2:] for w in ts)
def dist_pre2(ts):   return collections.Counter(w[:2] for w in ts)
def dist_bigram(ts):
    c = collections.Counter()
    for w in ts:
        x = '^' + w + '$'
        for i in range(len(x)-1): c[x[i:i+2]] += 1
    return c

def js(p, q):
    keys = set(p) | set(q); tp = sum(p.values()); tq = sum(q.values())
    P = {k: p.get(k,0)/tp for k in keys}; Q = {k: q.get(k,0)/tq for k in keys}
    M = {k: (P[k]+Q[k])/2 for k in keys}
    kl = lambda a: sum(a[k]*math.log2(a[k]/M[k]) for k in keys if a[k] > 0)
    return 0.5*kl(P) + 0.5*kl(Q)

def boot_js(tsA, tsB, n, reps, fn):
    """JS между случайными подсэмплами n токенов из A и B."""
    vals = []
    for _ in range(reps):
        a = random.sample(tsA, n); b = random.sample(tsB, n)
        vals.append(js(fn(a), fn(b)))
    return statistics.mean(vals), statistics.pstdev(vals)

def floor_js(ts, n, reps, fn):
    """шумовой пол: два НЕПЕРЕСЕКАЮЩИХСЯ подсэмпла n из одной руки."""
    vals = []
    for _ in range(reps):
        idx = random.sample(range(len(ts)), 2*n)
        a = [ts[i] for i in idx[:n]]; b = [ts[i] for i in idx[n:]]
        vals.append(js(fn(a), fn(b)))
    return statistics.mean(vals), statistics.pstdev(vals)

def floor_js_blocks(lines, n, reps, fn):
    """ЧЕСТНЫЙ пол: первая половина строк руки vs вторая (сохраняет тематический
    дрейф внутри руки) — подсэмплы n токенов из каждой половины."""
    half = len(lines)//2
    ta, tb = toks(lines[:half]), toks(lines[half:])
    if len(ta) < n or len(tb) < n: return None
    vals = []
    for _ in range(reps):
        vals.append(js(fn(random.sample(ta, n)), fn(random.sample(tb, n))))
    return statistics.mean(vals), statistics.pstdev(vals)

# ---------------- привычки (нужны строки) ----------------
def laafu(lines):
    first = collections.Counter(); mid = collections.Counter(); nf = nm = 0
    for ws in lines:
        for i, w in enumerate(ws):
            g = w[0]
            if i == 0: first[g] += 1; nf += 1
            elif i < len(ws)-1: mid[g] += 1; nm += 1
    if not nf or not nm: return 0.0
    keys = set(first) | set(mid)
    return 0.5*sum(abs(first[k]/nf - mid[k]/nm) for k in keys)

def adj_ed1(ts):
    hit = 0
    for a, b in zip(ts, ts[1:]):
        if a == b: hit += 1
        elif abs(len(a)-len(b)) <= 1:
            if len(a) == len(b):
                hit += sum(1 for x, y in zip(a, b) if x != y) == 1
            else:
                s, l = (a, b) if len(a) < len(b) else (b, a)
                i = j = sk = 0; ok = True
                while i < len(s) and j < len(l):
                    if s[i] == l[j]: i += 1; j += 1
                    else:
                        sk += 1; j += 1
                        if sk > 1: ok = False; break
                hit += ok
    return hit/len(ts) if len(ts) > 1 else 0

def meanlen(ts): return sum(len(w) for w in ts)/len(ts)
def TT(ts): return len(set(ts))/len(ts)
def wpl(lines): return statistics.mean(len(ws) for ws in lines)

HABITS = [('laafu', laafu, 'lines'), ('adj_ED1', adj_ed1, 'toks'),
          ('meanlen', meanlen, 'toks'), ('TT', TT, 'toks'), ('слов/строку', wpl, 'lines')]

def habit_boot(lines, nlines, reps):
    """метрики привычек на случайных подвыборках строк фикс. размера."""
    out = collections.defaultdict(list)
    for _ in range(reps):
        sub = random.sample(lines, nlines)
        ts = toks(sub)
        for name, fn, kind in HABITS:
            out[name].append(fn(sub if kind == 'lines' else ts))
    return {k: (statistics.mean(v), statistics.pstdev(v)) for k, v in out.items()}

# ================= ПРОГОН =================
REPS = 120
print("=== ИНВЕНТАРЬ ГРУПП ===")
for (h, L), lines in sorted(groups.items(), key=lambda x: (str(x[0][0]), str(x[0][1]))):
    ts = toks(lines)
    print(f"рука {h} / язык {L}: строк {len(lines)}, токенов {len(ts)}, типов {len(set(ts))}")

CODE_DISTS = [('слова', dist_word), ('суффикс-2', dist_suf2), ('префикс-2', dist_pre2), ('биграммы глифов', dist_bigram)]

def code_compare(tag, pairs, floors, n):
    print(f"\n=== КОДОВЫЙ СЛОЙ [{tag}], подсэмпл n={n} токенов, {REPS} реп ===")
    print(f"{'дистрибуция':>18} | " + " | ".join(f"{a}vs{b}" for a, b in pairs) + " | пол (внутри рук)")
    for dname, fn in CODE_DISTS:
        cells = []
        for a, b in pairs:
            m, s = boot_js(toks(groups[a]), toks(groups[b]), n, REPS, fn)
            cells.append(f"{m:.4f}")
        fl = []
        for g in floors:
            r = floor_js_blocks(groups[g], n, REPS, fn)
            if r: fl.append(r)
        flm = statistics.mean(x[0] for x in fl); fls = statistics.mean(x[1] for x in fl)
        # z каждой пары над БЛОЧНЫМ полом
        zs = []
        for a, b in pairs:
            m, s = boot_js(toks(groups[a]), toks(groups[b]), n, REPS, fn)
            zs.append((m - flm)/max(fls, 1e-9))
        zt = " ".join(f"z={z:+.1f}" for z in zs)
        print(f"{dname:>18} | " + " | ".join(cells) + f" | {flm:.4f}+-{fls:.4f}   {zt}")

# --- язык B: руки 2, 3, 5 ---
B2, B3, B5 = ('2','B'), ('3','B'), ('5','B')
nB = 400   # рука 5: 892 токена -> непересекающиеся 2x400 возможны
code_compare("язык B", [(B2,B3),(B2,B5),(B3,B5)], [B2,B3,B5], nB)

# --- язык A: рука 1 vs A-часть руки 3 ---
A1, A3 = ('1','A'), ('3','A')
tsA3 = toks(groups[A3])
nA = min(350, len(tsA3)//2)
code_compare("язык A", [(A1,A3)], [A1,A3], nA)

# --- ПРИВЫЧКИ внутри языка B ---
print(f"\n=== СЛОЙ ПРИВЫЧЕК [язык B], подвыборки строк, {REPS} реп ===")
nl = min(len(groups[B2]), len(groups[B3]), len(groups[B5])) // 1
nl = min(nl, 130)
stats = {g: habit_boot(groups[g], nl, REPS) for g in (B2, B3, B5)}
print(f"{'метрика':>12} | {'рука2':>16} | {'рука3':>16} | {'рука5':>16} | межручные z")
for name, _, _ in HABITS:
    row = []
    for g in (B2, B3, B5): row.append(stats[g][name])
    zs = []
    for i, j in [(0,1),(0,2),(1,2)]:
        s = max((row[i][1]+row[j][1])/2, 1e-9)
        zs.append((row[i][0]-row[j][0])/s)
    print(f"{name:>12} | " + " | ".join(f"{m:.3f}±{s:.3f}" for m, s in row) +
          " | " + " ".join(f"{p}z={z:+.1f}" for p, z in zip(['2-3','2-5','3-5'], zs)))

# --- перенос привычек руки 3 между языками ---
print(f"\n=== РУКА 3 МЕЖДУ ЯЗЫКАМИ (A-часть vs B-часть), пол = рука1-A vs рука2-B ===")
nl3 = min(len(groups[A3]), 70)
h3A = habit_boot(groups[A3], nl3, REPS)
h3B = habit_boot(groups[B3], nl3, REPS)
h1A = habit_boot(groups[A1], nl3, REPS)
h2B = habit_boot(groups[B2], nl3, REPS)
print(f"{'метрика':>12} | {'р3-A':>14} | {'р3-B':>14} | {'р1-A':>14} | {'р2-B':>14} | d(3A,3B) vs d(1A,2B)")
for name, _, _ in HABITS:
    a, b, c, e = h3A[name], h3B[name], h1A[name], h2B[name]
    d33 = abs(a[0]-b[0]); d12 = abs(c[0]-e[0])
    print(f"{name:>12} | {a[0]:.3f}±{a[1]:.3f} | {b[0]:.3f}±{b[1]:.3f} | {c[0]:.3f}±{c[1]:.3f} | {e[0]:.3f}±{e[1]:.3f} | {d33:.3f} vs {d12:.3f}")

# --- словарное перекрытие топ-слов (наглядно) ---
print("\n=== ПЕРЕКРЫТИЕ ТОП-50 СЛОВ (Жаккар), язык B ===")
def top50(g): return set(w for w, _ in collections.Counter(toks(groups[g])).most_common(50))
for a, b in [(B2,B3),(B2,B5),(B3,B5)]:
    A, Bs = top50(a), top50(b)
    print(f"руки {a[0]} vs {b[0]}: Жаккар {len(A&Bs)/len(A|Bs):.2f}")
# пол: топ-50 двух половин руки 2
ts2 = toks(groups[B2]); random.shuffle(ts2)
h1, h2_ = ts2[:len(ts2)//2], ts2[len(ts2)//2:]
s1 = set(w for w,_ in collections.Counter(h1).most_common(50))
s2 = set(w for w,_ in collections.Counter(h2_).most_common(50))
print(f"пол (2 половины руки 2): Жаккар {len(s1&s2)/len(s1|s2):.2f}")
