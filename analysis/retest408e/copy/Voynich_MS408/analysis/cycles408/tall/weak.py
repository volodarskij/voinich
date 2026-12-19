"""Convert strong-space group indices to indices after splitting weak spaces.
The transfer experiment's original 'agreed' sensitivity used identical indices.
This recheck restores any lost earlier commas explicitly.
"""
from transfer import *
from collate import split
def revised(ed):
    words={l.id:l.words for l in corpus(ed)}
    index={r['locus']:split(r[ed]) for r in read('reading.tsv')}
    corrected=set();before=set()
    for r in read('aligned_words.tsv'):
        k,j,w=r['locus'],int(r[ed+'_group']),r['EVA']
        strong=index[k]
        weak=words[k]
        assert strong[j-1]==w
        after=j+sum(a.count(',') for a in strong[:j-1])
        assert weak[after-1]==w,(k,j,w,strong,weak)
        corrected.add((k,after,w))
        if j<=len(weak) and weak[j-1]==w:before.add((k,j,w))
    return before,corrected
def run():
    changes=[];summary=[];ovals=[];flags=[];shared={}
    for ed in FILES:
        old,new=revised(ed)
        print(ed,len(old),len(new),len(old-new),len(new-old))
        delta=(old-new)|(new-old)
        changes.extend([ed,k,j,w,int((k,j,w) in old)] for k,j,w in sorted(delta))
        tab={(r['locus'],int(r['position']),int(r['offset'])):r for r in get('scores') if r['edition']==ed}
        obs=[]
        strong={r['locus']:split(r[ed]) for r in read('reading.tsv')}
        common={}
        for r in read('aligned_words.tsv'):
            k=r['locus'];j=int(r[ed+'_group'])
            after=j+sum(a.count(',') for a in strong[k][:j-1])
            common[k,after]=(k,int(r['ZL_group']),int(r['IT_group']))
        for z in events(ed):
            if z.where!='top_inner' or z.quire in PILOT:continue
            u=(z.id,z.pos,z.word)
            if (u in old)!=(u in new):flags.append([ed,z.id,z.pos,z.word,z.offset,z.tag,int(u in new)])
            if u not in new:continue
            r=tab[z.id,z.pos,z.offset]
            obs.append((z,{m:float(r[m]) for m in classes}))
            shared.setdefault((*common[z.id,z.pos],z.offset,z.word,z.tag),{})[ed]=obs[-1]
        qs=sorted(set(l.quire for l in regular(corpus(ed)) if l.quire not in PILOT))
        for name in ('p','k','ke'):
            models=['k','ke','p']
            rows=list(trials(obs,classes[name],models))
            for i,m in enumerate(models):
                summary.append([ed,name,m,*totals(rows,qs,i)])
                if name=='p':print(m,*summary[-1][5:10])
        if ed=='ZL':
            for r in get('oval_index'):
                u=(r['locus'],int(r['group']),r['EVA'])
                assert (u in old)==(r['sample']=='agree')
                if (u in old)!=(u in new):ovals.append([r['number'],*u,int(u in new)])
    print('oval changes',len(ovals))
    tbl('weak_changes','edition locus position EVA was_marked',changes)
    tbl('weak_flags','edition locus position EVA offset tag valid',flags)
    tbl('weak_oval','number locus position EVA valid',ovals)
    tbl('weak_transfer','edition hidden by quires pages pairs wins fraction low005 high995 equal_pages noT sign_greater sign_less',summary)
    stats=[]
    for ed in FILES:
        obs=[t[ed] for t in shared.values() if len(t)==2]
        for name in ('p','k','ke'):
            models=['k','ke','p']
            rows=list(trials(obs,classes[name],models))
            for i,m in enumerate(models):
                stats.append([ed,name,m,*totals(rows,qs,i)])
    tbl('weak_both','edition hidden by quires pages pairs wins fraction low005 high995 equal_pages noT sign_greater sign_less',stats)
if __name__=='__main__':run()
