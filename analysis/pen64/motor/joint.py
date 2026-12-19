"""Joint line and page-by-skeleton conditional test, supplementary to PLAN.md."""
from test_motor import sample, FAMILIES, iv, write
from collections import defaultdict, Counter
from itertools import combinations

def blocks(obs):
    # Direct each zero from a line to the skeleton, each one in reverse.
    # A balanced change has to be a union of directed cycles.
    edges = []
    adj, rev = defaultdict(list), defaultdict(list)
    for page,line,pos,word,sk,y in obs:
        a,b = ('r',line), ('s',page,sk)
        if y:
            a,b=b,a
        edges.append((a,b))
        adj[a].append(b)
        rev[b].append(a)
    seen, order = set(), []
    def walk(v):
        if v not in seen:
            seen.add(v)
            for w in adj[v]:
                walk(w)
            order.append(v)
    for a,b in edges:
        walk(a)
        walk(b)
    labels = {}
    def back(v,k):
        if v not in labels:
            labels[v]=k
            for w in rev[v]:
                back(w,k)
    for k,v in enumerate(reversed(order)):
        back(v,k)
    result = defaultdict(list)
    for j,(a,b) in enumerate(edges):
        if labels[a] == labels[b]:
            result[labels[a]].append(j)
    return list(result.values())

def distribution(obs,group,pairs):
    """Count assignments by number of matching pairs using an integer polynomial."""
    import math
    byline = defaultdict(list)
    for i in group:
        byline[obs[i][1]].append(i)
    assert len({obs[i][0] for i in group}) == 1
    skeletons = sorted({obs[i][-2] for i in group})
    lane = len(group).bit_length()+1
    units = {s:1<<(lane*j) for j,s in enumerate(skeletons)}
    highbits = sum(units.values())<<(lane-1)
    unit = {i:units[obs[i][-2]] for i in group}
    target = sum(unit[i]*obs[i][-1] for i in group)
    remaining = sum(unit.values())
    margin = Counter(obs[i][-2] for i in group)
    ones = Counter(obs[i][-2] for i in group if obs[i][-1])
    seen = Counter()
    # Coefficients never exceed 2**len(group). No carry into the next.
    width = len(group)+1
    states = {0:1}
    while byline:
        def score(line):
            used = seen + Counter(obs[i][-2] for i in byline[line])
            return math.prod(1+min(used[s],margin[s]-used[s],ones[s],margin[s]-ones[s])
                             for s in skeletons),-len(byline[line]),line
        line = min(byline,key=score)
        ids = byline.pop(line)
        seen.update(obs[i][-2] for i in ids)
        remaining -= sum(unit[i] for i in ids)
        options = defaultdict(int)
        for subset in combinations(ids, sum(obs[i][-1] for i in ids)):
            bits = {i: int(i in subset) for i in ids}
            matches = sum(bits.get(i,obs[i][-1])==bits.get(j,obs[j][-1]) for i,j in pairs[line])
            options[sum(unit[i] for i in subset)] += 1 << (matches*width)
        updated = defaultdict(int)
        for state,counts in states.items():
            for add,coef in options.items():
                nxt = state + add
                # A borrow in any lane signals a violated bound.
                if (target - nxt) & highbits or (nxt + remaining - target) & highbits:
                    continue
                updated[nxt] += counts*coef
        states = updated
    assert list(states) == [target]
    p = states[target]
    return [(p>>(width*j))% (1<<width) for j in range((p.bit_length()+width-1)//width)]

def evaluate(book,rows,fam,details):
    obs,lines,_ = sample(rows,fam)
    groups = blocks(obs)
    mobile = {i for group in groups for i in group}
    pairs = defaultdict(list)
    n = k = 0
    for ids,edges in lines:
        for i,j in edges[1]:
            if obs[i][-2] != obs[j][-2] and (i in mobile or j in mobile):
                pairs[obs[i][1]].append((i,j))
                n += 1
                k += obs[i][-1] == obs[j][-1]
    mass = [1]
    for group in groups:
        h = distribution(obs,group,pairs)
        matches = [(i,j) for line in {obs[z][1] for z in group} for i,j in pairs[line]]
        observed = sum(obs[i][-1]==obs[j][-1] for i,j in matches)
        assert h[observed] > 0
        details.append((book,fam,obs[group[0]][0],len(group),len(matches),observed,
                        sum(j*x for j,x in enumerate(h))/sum(h),sum(h),','.join(map(str,h))))
        updated = [0]*(len(mass)+len(h)-1)
        for i,a in enumerate(mass):
            for j,b in enumerate(h):
                updated[i+j] += a*b
        mass = updated
    assert mass[k] > 0
    total = sum(mass)
    exp = sum(i*x for i,x in enumerate(mass))/total
    sd = (sum(i*i*x for i,x in enumerate(mass))/total-exp**2)**0.5
    return (book,fam,len(mobile),n,k,round(exp,4),round(100*k/n,3),round(100*exp/n,3),
            round(100*(k-exp)/n,3),round(100*sd/n,3),round(sum(mass[k:])/total,7))

if __name__ == '__main__':
    data,details=[],[]
    for book in ('ZL','IT'):
        rows = [r for r in iv.read(book) if r.kind.startswith('P')]
        assert len(rows) == len(set(r.name for r in rows))
        for fam in FAMILIES:
            result = evaluate(book,rows,fam,details)
            print(result,flush=True)
            data.append(result)
    write('joint.tsv','book family movable pairs matched expected_n observed_pct expected_pct delta_pp null_sd_pp exact_p'.split(),data)
    write('blocks.tsv','book family page movable pairs matched expected_n assignments histogram_from_0'.split(),details)
