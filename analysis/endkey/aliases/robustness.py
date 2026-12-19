"""Check whether runs, isolated sides, or a few prefixes drive the conditional tests."""
from contrast import *
from math import comb
from bisect import bisect_left
def split(src,key):
    by=defaultdict(list)
    for r in src:
        label=fol(r[0][0]) if key=='leaf' else r[1]
        by[label].append(r)
    return by
def clean(lines,strategy):
    result={}
    for a,z in lines.items():
        relevant={w for w in z if re.fullmatch('.*e[e]?(?:o?d)?y',w)}
        if strategy=='no_exact' and any(z.count(w)>1 for w in relevant):continue
        if strategy=='one_match' and sum(w in relevant for w in z)>1:continue
        if strategy=='no_close':
            # Exclude multiple tokens from the same head in one line.
            stems=[re.sub('e[e]?(?:o?d)?y$','',w) for w in z if w in relevant]
            if len(stems)!=len(set(stems)):continue
        if strategy=='one_key':
            roots=[re.sub('e[e]?(?:o?d)?y$','',w) for w in z if w in relevant]
            if sum(w in ROOTS for w in roots)>1:continue
        if strategy=='mask_duplicates':
            z=[w if w not in relevant or z.index(w)==i else '' for i,w in enumerate(z)]
        result[a]=z
    return result
def signprob(delta):
    a=sum(d>1e-8 for d in delta);b=sum(d< -1e-8 for d in delta)
    n=a+b
    return a,b,min(1,2*sum(comb(n,i) for i in range(min(a,b)+1))/(2**n))
def main():
    remove=[];loo=[];summ=[];strata=[]
    for lab,src in sources():
        if lab=='open56':continue
        for method in ('all','mask_duplicates','no_exact','no_close','one_key','one_match'):
            data=list(rows(clean(src,method),True))
            for term in ('t_d','ee_d','other_ee_d'):
                v=exact(entries(data,term,True))
                remove.append([lab,method,term,*v])
                if lab=='strict' and term!='ee_d':print(method,term,*v[2:7])
                if method!='all':continue
                for cut in (['leaf','stem'] if term=='other_ee_d' else ['leaf']):
                    by=split(data,cut);vals=[];drop=[];eff=[]
                    for label in sorted(by):
                        z=exact(entries(by[label],term,True))
                        if not z[1]:continue
                        vals.append(z[3]-z[4])
                        fresh=[v for h,x in by.items() if h!=label for v in x]
                        s=exact(entries(fresh,term,True))
                        eff.append(s[5]);drop.append(float(s[6]))
                        loo.append([lab,term,cut,label,z[2],z[3],z[4],*s[2:7]])
                    plus,minus,p=signprob(vals)
                    summ.append([lab,term,cut,len(vals),plus,minus,'%.8g'%p,min(eff),max(eff),max(drop)])
                if term=='t_d':
                    for key in ['no_q','q','one_e','two_e','line_middle']:
                        sel=[row for row in data if {'no_q':not row[1].startswith('q'),'q':row[1].startswith('q'),'one_e':not row[2],'two_e':row[2],'line_middle':row[0][1]=='inside'}[key]]
                        strata.append([lab,key,*exact(entries(sel,term,True))])
    hdr='n groups movable observed expected MH_OR p Bonf7 yes_yes yes_no no_yes no_no'
    write('run_check.tsv','sample filter question '+hdr,remove)
    write('omission.tsv','sample question drop_by omitted n_in observed_in expected_in left_n observed expected MH_OR p',loo)
    write('direction.tsv','sample question drop_by informative positive negative sign_p min_OR max_OR max_p',summ)
    write('strata.tsv','sample condition '+hdr,strata)
if __name__=='__main__':main()
