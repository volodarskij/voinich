# -*- coding: utf-8 -*-
"""
Морфологический разбор слова Войнича по слотам + парадигматика + LAAFU-тест.

Слоты (из позиционного анализа):
  PREFIX  = q? (o|y|a)?  и/или начальный бенч (ch/sh/cth...)
  STEM    = тело (виселицы/бенчи/e-пробеги/связки)
  SUFFIX  = концовка: -aiin/-ain/-aiiin/-iin | -dy | -y | -ol/-or/-al/-ar | -l/-r/-m/-n/-s/-d
Здесь разбираем через явные множества префиксов/суффиксов (longest-match),
чтобы получить инвентарь основ и парадигмы.
"""
import json, re, collections

CORPUS = r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"

# суффиксы (длинные сначала), из данных о концовках слов
SUFFIXES = ['aiiin','aiin','aiir','aiil','aiim','aiie',
            'ain','air','ail','aim',
            'iin','iir','iil','iiin','iim',
            'edy','eedy','eey','eol','eor',
            'dy',' dy','ody','ol','or','al','ar','am','an',
            'chy','shy','chdy','shdy',
            'y','n','l','r','m','s','d','o','e']
SUFFIXES = sorted(set(s.strip() for s in SUFFIXES), key=len, reverse=True)

# префиксы (длинные сначала), из данных о зачинах слов
PREFIXES = ['qok','qot','qop','qof','qok','qol','qor','qo','q',
            'ok','ot','op','of','okch','ockh',
            'och','osh','ol','or','o',
            'ych','ysh','yk','yt','y',
            'cheo','cho','cho','ch','sho','sh',
            'cth','ckh','cph','cfh',
            'da','do','d','s','l','r','a']
PREFIXES = sorted(set(PREFIXES), key=len, reverse=True)

def load():
    with open(CORPUS,encoding='utf-8') as f: d=json.load(f)
    return d['lines']

def toks(lines,lang=None,filt=lambda ln,i,ws:True):
    out=[]
    for ln in lines:
        if lang and ln['lang']!=lang: continue
        ws=[w for w in ln['words'] if '?' not in w and '*' not in w]
        for i,w in enumerate(ws):
            if filt(ln,i,ws): out.append(w)
    return out

def segment(w):
    """greedy: prefix (longest) + suffix (longest, из остатка) -> (pre, stem, suf)."""
    pre=''
    for p in PREFIXES:
        if w.startswith(p) and len(w)-len(p)>=1:
            pre=p; break
    rest=w[len(pre):]
    suf=''
    for s in SUFFIXES:
        if rest.endswith(s) and len(rest)-len(s)>=0:
            suf=s; break
    stem=rest[:len(rest)-len(suf)]
    return pre,stem,suf

def main():
    lines=load()
    allt=toks(lines)
    # 1) инвентарь суффиксов и префиксов
    sufc=collections.Counter(); prec=collections.Counter(); stemc=collections.Counter()
    for w in allt:
        p,st,s=segment(w)
        sufc[s]+=1; prec[p]+=1
        if st: stemc[st]+=1
    print("ТОП-СУФФИКСЫ:", ', '.join(f"{s or '∅'}({c})" for s,c in sufc.most_common(18)))
    print("ТОП-ПРЕФИКСЫ:", ', '.join(f"{p or '∅'}({c})" for p,c in prec.most_common(18)))
    print("ТОП-ОСНОВЫ:  ", ', '.join(f"{s}({c})" for s,c in stemc.most_common(18)))
    print(f"Уникальных основ: {len(stemc)} | суффиксов: {len(sufc)} | префиксов: {len(prec)}")

    # 2) парадигматика: сколько разных суффиксов берёт каждая частая основа
    stem_suf=collections.defaultdict(set); stem_pre=collections.defaultdict(set)
    for w in allt:
        p,st,s=segment(w)
        if st: stem_suf[st].add(s); stem_pre[st].add(p)
    print("\nПАРАДИГМЫ частых основ (основа: набор суффиксов):")
    for st,_ in stemc.most_common(8):
        sfx=sorted(stem_suf[st], key=lambda x:-sufc[x])[:8]
        print(f"  {st:6s} + {{{', '.join(x or '∅' for x in sfx)}}}  (#суф={len(stem_suf[st])}, #преф={len(stem_pre[st])})")

    # 3) LAAFU: морфология зависит от позиции в строке?
    first=toks(lines,filt=lambda ln,i,ws:i==0)
    mid  =toks(lines,filt=lambda ln,i,ws:0<i<len(ws)-1)
    last =toks(lines,filt=lambda ln,i,ws:i==len(ws)-1 and len(ws)>1)
    def prof(ts):
        pc=collections.Counter(); sc=collections.Counter()
        for w in ts:
            p,st,s=segment(w); pc[p[:1] or '∅']+=1; sc[s or '∅']+=1
        n=len(ts)
        return n,pc,sc
    print("\nLAAFU — доля слов на q- и первый глиф по позиции в строке:")
    for name,ts in [("ПЕРВОЕ слово строки",first),("СЕРЕДИНА",mid),("ПОСЛЕДНЕЕ",last)]:
        n=len(ts)
        q=100*sum(1 for w in ts if w.startswith('q'))/n
        o=100*sum(1 for w in ts if w.startswith('o'))/n
        y=100*sum(1 for w in ts if w.startswith('y'))/n
        ch=100*sum(1 for w in ts if w[:2] in('ch','sh'))/n
        d=100*sum(1 for w in ts if w.startswith('d'))/n
        ey=100*sum(1 for w in ts if w.endswith('y'))/n
        en=100*sum(1 for w in ts if w.endswith('n'))/n
        print(f"  {name:22s} n={n:5d} | q-{q:4.1f} o-{o:4.1f} y-{y:4.1f} ch/sh-{ch:4.1f} d-{d:4.1f} || -y{ey:4.1f} -n{en:4.1f}")

if __name__=='__main__':
    main()
