# -*- coding: utf-8 -*-
"""
ТЕСТ «СУДОКУ»: насыщена ли система ограничениями (решаема) или недоограничена (нет).

Аналогия пользователя точна: судоку решаемо, потому что жёсткие ограничения оставляют
МАЛО решений; распространение ограничений схлопывает клетки к единственному значению.
Вопрос: у Войнича внутренних ограничений хватает, чтобы неверная расстановка смыслов
упёрлась в противоречие?

Операционализация. Смысл «закольцован» => любая расстановка значений, сохраняющая ВСЕ
наблюдаемые распределения, внутренне неразличима (= альтернативное решение судоку). Два кода
ВЗАИМОЗАМЕНЯЕМЫ, если их распределительные подписи расходятся не больше, чем две половины
ОДНОГО кода (шумовой пол, split-half). «Множество путаницы» кода = сколько других кодов ему
неотличимы. Большие множества => много решений по симметрии => судоку недоопределено.

Главный тест (механизм судоку): СХЛОПЫВАЮТСЯ ли множества путаницы к 1 по мере ДОБАВЛЕНИЯ
ограничений (соседи -> +раздел -> +позиция в строке)? В судоку добавление ограничений ведёт
к единственности. Если здесь выходит на плато >> 1 — распространением ограничений не решить,
нужен ВНЕШНИЙ якорь. Остаточная неоднозначность в БИТАХ = сколько инфо должен дать якорь.
"""
import re, os, sys, json, math, random, collections
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import morph
random.seed(51)

BASE=r"C:\Users\vover\OneDrive\Документы\antigravity\voinich"
CORPUS=BASE+r"\analysis\corpus.json"
MULTI=['cth','ckh','cph','cfh','ch','sh']
def gunits(w):
    o=[];i=0
    while i<len(w):
        for m in MULTI:
            if w.startswith(m,i): o.append(m);i+=len(m);break
        else: o.append(w[i]);i+=1
    return o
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
    return [(ln['folio'],[w for w in ln['words'] if '?' not in w and '*' not in w])
            for ln in d['lines'] if [w for w in ln['words'] if '?' not in w and '*' not in w]]

def cosd(a,b):
    if not a or not b: return 1.0
    if len(a)>len(b): a,b=b,a
    num=sum(v*b.get(k,0) for k,v in a.items())
    da=math.sqrt(sum(v*v for v in a.values())); db=math.sqrt(sum(v*v for v in b.values()))
    return 1-(num/(da*db)) if da and db else 1.0

def build_occ(lines):
    """occ[w] = список (right, left, section, posbucket) по каждому вхождению."""
    occ=collections.defaultdict(list)
    for fo,ws in lines:
        s=sec(fo); n=len(ws)
        for i,w in enumerate(ws):
            r=ws[i+1] if i<n-1 else '␃'
            l=ws[i-1] if i>0 else '␂'
            pb=('init' if i==0 else 'last' if i==n-1 else
                'early' if i<n/3 else 'late' if i>2*n/3 else 'mid')
            occ[w].append((r,l,s,pb))
    return occ

def sig(occ_list, idxs):
    R=collections.Counter(); L=collections.Counter(); S=collections.Counter(); P=collections.Counter()
    for k in idxs:
        r,l,s,pb=occ_list[k]; R[r]+=1; L[l]+=1; S[s]+=1; P[pb]+=1
    return R,L,S,P

def layer_dists(sa, sb, layers):
    R1,L1,S1,P1=sa; R2,L2,S2,P2=sb
    d={}
    d['R']=cosd(R1,R2); d['L']=cosd(L1,L2); d['S']=cosd(S1,S2); d['P']=cosd(P1,P2)
    return d

def main():
    lines=load()
    occ=build_occ(lines)
    freq={w:len(v) for w,v in occ.items()}
    codes=[w for w in occ if freq[w]>=25]
    print(f"Контентных кодов (freq>=25): {len(codes)}")

    # шумовой пол: split-half self-distance по слоям
    selfd={ly:[] for ly in ['R','L','S','P']}
    sigs={}
    for w in codes:
        idx=list(range(freq[w])); random.shuffle(idx)
        h1,h2=idx[:len(idx)//2], idx[len(idx)//2:]
        sa=sig(occ[w],h1); sb=sig(occ[w],h2)
        d=layer_dists(sa,sb,None)
        for ly in selfd: selfd[ly].append(d[ly])
        sigs[w]=sig(occ[w],idx)   # полная подпись
    thr={ly:sorted(selfd[ly])[int(0.90*len(selfd[ly]))] for ly in selfd}  # 90-й перцентиль шума
    print("Шумовой пол (90-й перцентиль split-half self-distance) по слоям:")
    print("  " + ", ".join(f"{ly}={thr[ly]:.3f}" for ly in ['R','L','S','P']))

    # попарные расстояния
    pd={}
    for i in range(len(codes)):
        for j in range(i+1,len(codes)):
            a,b=codes[i],codes[j]
            pd[(a,b)]=layer_dists(sigs[a],sigs[b],None)

    def confusion_sets(active):
        conf={w:0 for w in codes}
        for (a,b),d in pd.items():
            indist = all(d[ly] <= max(thr[ly], 1e-9) for ly in active)
            if indist:
                conf[a]+=1; conf[b]+=1
        return conf

    print("\nМЕХАНИЗМ СУДОКУ: схлопываются ли множества путаницы при ДОБАВЛЕНИИ ограничений?")
    print("  (среднее число кодов, неотличимых от данного при данном наборе ограничений)")
    stages=[('соседи справа',['R']),
            ('+сосед слева',['R','L']),
            ('+раздел',['R','L','S']),
            ('+позиция в строке',['R','L','S','P'])]
    prev=None; results=[]
    for name,active in stages:
        conf=confusion_sets(active)
        vals=list(conf.values())
        mean=sum(vals)/len(vals)
        med=sorted(vals)[len(vals)//2]
        zero=sum(1 for v in vals if v==0)
        # остаточная неоднозначность в битах: log2(1+размер множества)
        bits=sum(math.log2(1+v) for v in vals)/len(vals)
        results.append((name,mean,med,zero,bits))
        print(f"  {name:22s}: среднее={mean:5.1f} медиана={med:3d} "
              f"уникальных(0)={zero:3d}/{len(codes)} | остаток≈{bits:.2f} бит/код")

    m0=results[0][1]; m1=results[-1][1]
    print(f"\nДинамика: {m0:.1f} -> {m1:.1f} при полном стеке ограничений "
          f"({'СХЛОПЫВАЕТСЯ к единственности (решаемо как судоку)' if m1<1.0 else 'ВЫХОДИТ НА ПЛАТО >>1 (недоопределено)'})")
    total_bits=results[-1][4]*len(codes)
    print(f"Остаточная неоднозначность после ВСЕХ внутренних ограничений: "
          f"~{results[-1][4]:.2f} бит/код, ~{total_bits:.0f} бит на {len(codes)} кодов.")
    print("Столько информации обязан принести ВНЕШНИЙ якорь — внутри её взять неоткуда.")

    # показать пример взаимозаменяемой группы (полный стек)
    conf_full=confusion_sets(['R','L','S','P'])
    groups=collections.defaultdict(list)
    seen=set()
    example=None
    for (a,b),d in pd.items():
        if all(d[ly]<=thr[ly] for ly in ['R','L','S','P']):
            example=(a,b,freq[a],freq[b]); break
    print("\nПример ВЗАИМОЗАМЕНЯЕМОЙ пары (неразличимы даже под всеми ограничениями):")
    if example:
        a,b,fa,fb=example
        print(f"  '{a}' (freq {fa}) <-> '{b}' (freq {fb}) — поменять их значения местами "
              f"внутренне НЕОБНАРУЖИМО. Агент выбрал бы между ними по своему прайору, не по данным.")
    else:
        print("  (нет пар, неотличимых под полным стеком — редкий признак решаемости!)")

    json.dump({'n_codes':len(codes),'thresholds':thr,
               'stages':[{'constraints':n,'mean_confusion':round(m,2),'median':md,
                          'unique':z,'residual_bits':round(b,3)} for n,m,md,z,b in results]},
              open(BASE+r"\analysis\constraint_density.json",'w',encoding='utf-8'),
              ensure_ascii=False,indent=1)
    print("\nСохранено: analysis/constraint_density.json")

if __name__=='__main__':
    main()
