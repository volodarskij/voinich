# -*- coding: utf-8 -*-
"""
VOYNICH READER — рабочий инструмент чтения по слотовой грамматике.
Разбирает любое слово/строку EVA в морфологические слоты, проверяет
валидность, помечает A/B-типичность, служебное/контентное, признаки
склейки слов, и умеет ГЕНЕРИРОВАТЬ валидные слова Войнича.

Использование:
  python reader.py "qokeedy chedy qokaiin"
  python reader.py --demo
  python reader.py --gen 20
"""
import json, re, sys, collections, random
random.seed(0)
CORPUS = r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"

# ---------- грамматика (из grammar.py) ----------
GALLOWS=r'(?:c[ktpf]h|[ktpf])'; BENCH=r'(?:ch|sh)'; E=r'e{0,3}'
BODYUNIT=rf'(?:{BENCH}|{GALLOWS}|[dlrst]){E}[oa]?'
BODY=rf'{E}(?:{BODYUNIT})*'
SUF=r'(?:[oa]?i{0,3}[nmr]|d?y|[oa]?[lrmsdn])?'
PRE=rf'q?[oya]?'
WORD_RE=re.compile(rf'^{PRE}{BODY}{SUF}$')

# ---------- сегментация на слоты ----------
PREFIXES=sorted({'qok','qot','qop','qof','qol','qo','q','ok','ot','op','of',
    'och','osh','ol','or','o','ych','ysh','yk','yt','y','cheo','cho','ch',
    'sho','sh','cth','ckh','cph','cfh','da','do','d','s','l','r','a'},key=len,reverse=True)
SUFFIXES=sorted({'aiiin','aiin','aiir','aiil','aiim','ain','air','ail','aim',
    'iin','iir','iil','iiin','edy','eedy','eey','eol','eor','dy','ody','ol',
    'or','al','ar','am','an','chy','shy','y','n','l','r','m','s','d','o','e'},key=len,reverse=True)

# ---------- модель из корпуса (для классификации) ----------
def load_model():
    with open(CORPUS,encoding='utf-8') as f: d=json.load(f)
    freqA=collections.Counter(); freqB=collections.Counter(); freq=collections.Counter()
    for ln in d['lines']:
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            freq[w]+=1
            if ln['lang']=='A': freqA[w]+=1
            elif ln['lang']=='B': freqB[w]+=1
    return freq,freqA,freqB
FREQ,FREQA,FREQB=load_model()
NA=sum(FREQA.values()); NB=sum(FREQB.values())

def segment(w):
    pre=''
    for p in PREFIXES:
        if w.startswith(p) and len(w)-len(p)>=1: pre=p; break
    rest=w[len(pre):]; suf=''
    for s in SUFFIXES:
        if rest.endswith(s): suf=s; break
    core=rest[:len(rest)-len(suf)]
    return pre,core,suf

def classify(w):
    valid=bool(WORD_RE.match(w))
    pre,core,suf=segment(w)
    f=FREQ.get(w,0)
    # A/B склонность (сглаженная относительная частота)
    ra=(FREQA.get(w,0)+0.5)/(NA+1); rb=(FREQB.get(w,0)+0.5)/(NB+1)
    lean='B' if rb>2*ra else ('A' if ra>2*rb else '—')
    role='служебное' if f>=150 else ('контентное' if f<=5 else 'обычное')
    # признак склейки: внутренний суффиксальный -y не в конце
    split = bool(re.search(r'y.', w)) and w.count('y')>=1 and re.search(r'y(?=[a-z])',w) is not None
    return dict(word=w,valid=valid,pre=pre,core=core,suf=suf,freq=f,lean=lean,role=role,split=split)

def render(w):
    c=classify(w)
    mark='OK ' if c['valid'] else 'XX '
    slot=f"[{c['pre'] or '∅'}|{c['core'] or '∅'}|{c['suf'] or '∅'}]"
    flags=[]
    if c['lean']!='—': flags.append(f"тяготеет к {c['lean']}")
    flags.append(c['role'])
    if not c['valid']: flags.append("НЕ по грамматике (возможна склейка/ошибка)")
    return f"  {mark}{w:12s} {slot:22s} f={c['freq']:<4d} {', '.join(flags)}"

# ---------- генератор валидных слов ----------
def gen_word():
    pre=random.choice(['qok','qot','qo','ok','ot','ch','sh','o','y','d','s','','','o','ch'])
    core=random.choice(['','e','ee','eee','k','t','ke','te','ch','d','l','ked','eod'])
    suf=random.choice(['y','dy','edy','aiin','ain','ol','or','al','ar','y','dy','aiin','','r','l'])
    w=pre+core+suf
    return w if WORD_RE.match(w) and len(w)>=2 else gen_word()

def main():
    args=sys.argv[1:]
    if not args or args[0]=='--demo':
        print("=== ДЕМО: первые слова f1r.1 и типичная строка Currier B ===")
        demo=["fachys","ykal","ar","ataiin","shol","shory","cthres","y","kor","sholdy",
              "qokeedy","chedy","qokaiin","shedy","qokeey","chody","daiin"]
        for w in demo: print(render(w))
        print("\n=== Генерация 12 псевдо-слов Войнича по грамматике ===")
        print("  "+', '.join(sorted({gen_word() for _ in range(40)})[:12]))
    elif args[0]=='--gen':
        n=int(args[1]) if len(args)>1 else 20
        print(', '.join(sorted({gen_word() for _ in range(n*3)})[:n]))
    else:
        for tok in ' '.join(args).replace('.',' ').split():
            print(render(tok))

if __name__=='__main__':
    main()
