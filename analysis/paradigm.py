# -*- coding: utf-8 -*-
"""
РЕШАЮЩИЙ ТЕСТ (по критике лингвиста): настоящая ли морфология, или видимость?
Настоящая флексия => (1) основы кластеризуются в НЕМНОГО классов склонения (общие
наборы суффиксов); (2) матрица основа×суффикс низкоранговая; (3) возможна гармония гласных.
Генерация само-цитирования такого предсказать НЕ может.
Сравниваем РЕАЛ vs граф-генератор.
"""
import json, collections, re, math, random, statistics
random.seed(1)
CORPUS=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"

SUFFIXES=sorted({'aiin','ain','aiir','air','aiil','iin','iir','in','edy','eedy','eey',
    'dy','ody','ol','or','al','ar','am','an','y','n','l','r','m','s','d','o','e'},key=len,reverse=True)
PREFIXES=sorted({'qok','qot','qo','q','ok','ot','o','ych','y','cheo','cho','ch','sho','sh',
    'cth','ckh','da','d','s','l','r','a'},key=len,reverse=True)

def seg(w):
    pre=''
    for p in PREFIXES:
        if w.startswith(p) and len(w)-len(p)>=1: pre=p;break
    rest=w[len(pre):]; suf=''
    for s in SUFFIXES:
        if rest.endswith(s): suf=s;break
    stem=rest[:len(rest)-len(suf)]
    return pre,stem,suf

def toks(lang=None):
    d=json.load(open(CORPUS,encoding='utf-8'))
    return [w for ln in d['lines'] if(not lang or ln['lang']==lang)
            for w in ln['words'] if '?' not in w and '*' not in w]

def stem_suffix_matrix(tokens, minstem=8):
    ss=collections.defaultdict(collections.Counter)
    for w in tokens:
        p,st,s=seg(w)
        if st and s: ss[st][s]+=1
    stems=[st for st in ss if sum(ss[st].values())>=minstem]
    return ss, stems

def paradigm_stats(tokens, name):
    ss,stems=stem_suffix_matrix(tokens)
    allsuf=sorted({s for st in stems for s in ss[st]})
    # (1) кластеризация: у скольких РАЗНЫХ наборов суффиксов основы? (мало=классы склонения)
    sig=collections.Counter()
    for st in stems:
        top=frozenset([s for s,_ in ss[st].most_common(4)])
        sig[top]+=1
    # доля основ, попадающих в топ-6 самых частых 'парадигм-сигнатур'
    total=len(stems); top6=sum(c for _,c in sig.most_common(6))
    cluster=top6/total if total else 0
    # (2) вокальная гармония: зависит ли гласная суффикса от гласной основы?
    #     возьмём последнюю 'гласную' основы (o/e/a/y) и первую гласную суффикса
    def vowels(x): return [c for c in x if c in 'oeay']
    pairs=collections.Counter()
    base=collections.Counter()
    for w in tokens:
        p,st,s=seg(w)
        vs=vowels(st); vf=vowels(s)
        if vs and vf: pairs[(vs[-1],vf[0])]+=1; base[vs[-1]]+=1
    # взаимная информация I(стем-гласная; суффикс-гласная)
    tot=sum(pairs.values());
    pv=collections.Counter(); qv=collections.Counter()
    for (a,b),c in pairs.items(): pv[a]+=c; qv[b]+=c
    mi=0
    for (a,b),c in pairs.items():
        pab=c/tot; pa=pv[a]/tot; pb=qv[b]/tot
        if pab>0: mi+=pab*math.log2(pab/(pa*pb))
    return dict(nstems=len(stems), nsuf=len(allsuf), cluster=cluster, harmony_MI=mi)

def graphwalk_gen(tokens):
    from gen_battery import load, generate
    # используем настроенный генератор (порождение), чтобы сравнить парадигму
    lines=load()
    return [w for _,_,ws in generate(lines) for w in ws]

def main():
    for name,ts in [('РЕАЛ весь', toks()), ('РЕАЛ A', toks('A')), ('РЕАЛ B', toks('B'))]:
        st=paradigm_stats(ts,name)
        print(f"{name:11s}: основ={st['nstems']:4d} суф={st['nsuf']:2d} | "
              f"кластеризация(топ-6 парадигм)={st['cluster']:.2f} | гармония MI={st['harmony_MI']:.3f}")
    print("  --- контроль: порождающий генератор ---")
    gen=graphwalk_gen(None)
    stg=paradigm_stats(gen,'ГЕН')
    print(f"{'ГЕН':11s}: основ={stg['nstems']:4d} суф={stg['nsuf']:2d} | "
          f"кластеризация={stg['cluster']:.2f} | гармония MI={stg['harmony_MI']:.3f}")
    print("\nЯзык => кластеризация ВЫШЕ (мало классов склонения) и/или гармония MI ВЫШЕ,")
    print("чем у генератора. Если реал ≈ генератор — морфология лишь видимость (генерация).")

if __name__=='__main__':
    main()
