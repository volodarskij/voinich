# -*- coding: utf-8 -*-
"""
Тест на НАЛИЧИЕ информации (осмысленность), а не только структуры.
1) Тематические разделы: различается ли словарь по разделам рукописи больше,
   чем при случайном разбиении? (Jensen-Shannon дивергенция vs перемешанный baseline)
2) Burstiness: концентрируются ли 'контентные' слова на немногих страницах
   (как термины в реальном тексте), тогда как частотные 'служебные' размазаны.
"""
import json, collections, math, random, re
random.seed(7)
CORPUS = r"C:\Users\vover\OneDrive\Документы\antigravity\voinich\analysis\corpus.json"

# приблизительные тематические разделы по номеру фолио (общепринятые границы)
def section(folio):
    m=re.match(r'f(\d+)',folio);
    if not m: return 'other'
    n=int(m.group(1))
    if n<=66: return 'herbal'
    if n<=73: return 'astro'
    if n<=84: return 'bio'      # balneological
    if n<=86: return 'cosmo'
    if n<=102: return 'pharma'
    return 'recipes'

def load():
    with open(CORPUS,encoding='utf-8') as f: d=json.load(f)
    return d['lines']

def sec_tokens(lines):
    sec=collections.defaultdict(list)
    folio_tokens=collections.defaultdict(list)
    for ln in lines:
        s=section(ln['folio'])
        for w in ln['words']:
            if '?' in w or '*' in w: continue
            sec[s].append(w); folio_tokens[ln['folio']].append(w)
    return sec, folio_tokens

def js_div(p,q):
    keys=set(p)|set(q)
    def norm(d):
        t=sum(d.values()); return {k:d.get(k,0)/t for k in keys}
    P=norm(p); Q=norm(q); M={k:(P[k]+Q[k])/2 for k in keys}
    def kl(a,b):
        return sum(a[k]*math.log2(a[k]/b[k]) for k in keys if a[k]>0)
    return 0.5*kl(P,M)+0.5*kl(Q,M)

def mean_pairwise_js(groups):
    names=list(groups)
    tot=0;cnt=0
    for i in range(len(names)):
        for j in range(i+1,len(names)):
            tot+=js_div(collections.Counter(groups[names[i]]),
                        collections.Counter(groups[names[j]]))
            cnt+=1
    return tot/cnt

def main():
    lines=load()
    sec,folio_tokens=sec_tokens(lines)
    print("Токенов по разделам:", {k:len(v) for k,v in sec.items()})
    real_js=mean_pairwise_js(sec)
    # baseline: перемешать принадлежность всех токенов к разделам, сохранив размеры
    allt=[w for v in sec.values() for w in v]
    sizes=[(k,len(v)) for k,v in sec.items()]
    base=[]
    for _ in range(20):
        random.shuffle(allt)
        groups={}; idx=0
        for k,sz in sizes:
            groups[k]=allt[idx:idx+sz]; idx+=sz
        base.append(mean_pairwise_js(groups))
    bmean=sum(base)/len(base)
    print(f"\nСредняя попарная JS-дивергенция словарей разделов:")
    print(f"  РЕАЛЬНОЕ разбиение по разделам: {real_js:.4f} бит")
    print(f"  Случайное разбиение (baseline): {bmean:.4f} бит (мин {min(base):.4f} макс {max(base):.4f})")
    print(f"  Отношение real/baseline: {real_js/bmean:.2f}x")
    print("  => >1 значит: разделы имеют РЕАЛЬНО различный словарь (тематичность).")

    # 2) Burstiness: концентрация слова по фолио. Для каждого частого слова —
    # доля его вхождений на самом 'богатом' им фолио.
    folios=list(folio_tokens)
    wf=collections.Counter(w for v in folio_tokens.values() for w in v)
    word_folio=collections.defaultdict(collections.Counter)
    for fo,ws in folio_tokens.items():
        for w in ws: word_folio[w][fo]+=1
    print("\nBurstiness частых слов (доля вхождений на топ-фолио; выше=контентнее):")
    for w,c in wf.most_common(10):
        top=word_folio[w].most_common(1)[0][1]
        nf=len(word_folio[w])
        print(f"  {w:8s} freq={c:4d} на {nf:3d} фолио, топ-фолио держит {100*top/c:4.1f}%")
    print("  ...сравнить со средне-редкими:")
    mids=[w for w,c in wf.items() if 8<=c<=15]
    random.shuffle(mids)
    for w in mids[:6]:
        c=wf[w]; top=word_folio[w].most_common(1)[0][1]; nf=len(word_folio[w])
        print(f"  {w:8s} freq={c:4d} на {nf:3d} фолио, топ-фолио держит {100*top/c:4.1f}%")

if __name__=='__main__':
    main()
