# -*- coding: utf-8 -*-
"""
Слотовая грамматика слова Войнича как конечный автомат (регэксп).
Проверка: (1) покрытие реальных токенов/типов,
          (2) покрытие слов со случайно перемешанными буквами (baseline).
Если грамматика принимает реальные слова много чаще перемешанных — она
захватила настоящую позиционную структуру.
"""
import json, re, random, collections

CORPUS = r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"
random.seed(42)

def load_tokens(lang=None):
    with open(CORPUS,encoding='utf-8') as f: d=json.load(f)
    out=[]
    for ln in d['lines']:
        if lang and ln['lang']!=lang: continue
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            out.append(w)
    return out

# --- Слотовая грамматика (левый->правый порядок зон) ---
# Зоны выведены из позиционного анализа:
#  P0: q (опц.)
#  P1: начальный o / y / a (опц.)
#  MID: тело = последовательность из (бенч|виселица|бенч-виселица|d|l|r|s|t|k) с e-пробегами и o/a-связками
#  SUF: суффиксная группа: (a? i{0,3} n) | (a?[lrm]) | d? y | o? [lr] ...
# Чтобы не тавтологизировать, тело ограничено конкретными классами и порядком.

GALLOWS = r'(?:c[ktpf]h|[ktpf])'         # k t p f и бенч-виселицы cth ckh cph cfh
BENCH   = r'(?:ch|sh)'
E       = r'e{0,3}'

# тело: чередование опорных согласных/бенчей/виселиц с e-пробегами и связками o/a
BODYUNIT = rf'(?:{BENCH}|{GALLOWS}|[dlrst]){E}[oa]?'
BODY     = rf'{E}(?:{BODYUNIT})*'        # тело может начинаться с e-пробега (ey, eey)

# суффикс: минимная группа -aiin/-ain/-aiiin/-iin, либо -y/-dy/-ol/-or/-al/-ar/-am/-l/-r/-m/-n/-s/-d
SUF = r'(?:[oa]?i{0,3}[nmr]|d?y|[oa]?[lrmsdn])?'

PRE = rf'q?[oya]?'

WORD_RE = re.compile(rf'^{PRE}{BODY}{SUF}$')

def coverage(tokens):
    ok=sum(1 for w in tokens if WORD_RE.match(w))
    return ok, len(tokens)

def shuffled(tokens):
    out=[]
    for w in tokens:
        cs=list(w); random.shuffle(cs); out.append(''.join(cs))
    return out

def main():
    for lang in [None,'A','B']:
        toks=load_tokens(lang)
        types=list(set(toks))
        ok_t,n_t=coverage(toks)
        ok_ty,n_ty=coverage(types)
        sh=shuffled(toks)
        ok_sh,n_sh=coverage(sh)
        print("="*60)
        print("ЯЗЫК:",lang or "ВЕСЬ")
        print(f"  Покрытие ТОКЕНОВ:  {100*ok_t/n_t:.1f}%  ({ok_t}/{n_t})")
        print(f"  Покрытие ТИПОВ:    {100*ok_ty/n_ty:.1f}%  ({ok_ty}/{n_ty})")
        print(f"  Покрытие ПЕРЕМЕШАННЫХ: {100*ok_sh/n_sh:.1f}%  <- baseline")
        # какие реальные слова НЕ приняты
        rej=[w for w in types if not WORD_RE.match(w)]
        c=collections.Counter(w for w in toks if not WORD_RE.match(w))
        print("  Примеры непокрытых частых слов:", ', '.join(f"{w}({n})" for w,n in c.most_common(12)))

if __name__=='__main__':
    main()
