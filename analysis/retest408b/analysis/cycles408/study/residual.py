"""Unique parsing of a word in the entire language L times R.
Only the existence of a two-way split is tested. Boundaries between labels are given."""
from collections import defaultdict

def guard(model,bank):
    # Forbid a residual u both as an extension of some prefix a and a prefix
    # removed from some suffix u.b. Then a.u + b = a + u.b would conflict.
    extensions=[defaultdict(list),defaultdict(list)]
    for j in (0,1):
        for x,t in bank[j].items():
            for i in range(1,len(x)):
                v,u=(x[:i],x[i:]) if j==0 else (x[i:],x[:i])
                if v in bank[j]:extensions[j][u].append((t,bank[j][v]))
    for rest in sorted(set(extensions[0])&set(extensions[1])):
        flag=model.addBinary()
        for col1,col2 in extensions[0][rest]:model.addConstr(col1+col2<=1+flag)
        for col1,col2 in extensions[1][rest]:model.addConstr(col1+col2<=2-flag)
def parses(solutions):
    a,b=({t[j] for t in solutions.values()} for j in (0,1))
    seen=set()
    for x in a:
        for y in b:seen.add(x+y)
    return len(a)*len(b)-len(seen)
