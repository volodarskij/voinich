"""Explore the effect of only one edge and of keeping that edge constant."""
from transfer import *
from dataclasses import replace
def run():
    output=[];non=[];edges=[]
    for ed in FILES:
        sample=list(events(ed))
        qs=sorted(set(l.quire for l in regular(corpus(ed)) if l.quire not in PILOT))
        for mode in ('both','left','right','previous','after','first_left','locus','same_L','same_R','same_after','same_before','specific','within_o','within_qo','neither'):
            def transform(z):
                if mode=='left':return replace(z,right='')
                if mode=='right':return replace(z,left='')
                if mode=='previous':return replace(z,right='',left=z.left[-1:])
                if mode=='after':return replace(z,left='',right=z.right[:1])
                if mode=='first_left':return replace(z,left=z.left if z.left in ('','qo','o','l','y') else '*',right='')
                return z
            def group(z):
                if mode=='locus':return z.id
                if mode=='same_L':return z.page+'.'+z.left
                if mode=='same_R':return z.page+'.'+z.right
                if mode=='same_after':return z.page+'.'+z.right[0]
                if mode=='same_before':return z.page+'.'+z.left[-1:]
                return z.page
            def accept(z):
                if mode=='specific':return z.left in ('o','qo')
                if mode=='within_o':return z.left=='o'
                if mode=='within_qo':return z.left=='qo'
                if mode=='neither':return z.left not in ('o','qo')
                return True
            if mode in ('both','left','right','previous','after','first_left'):
                res=[(z,p) for z,p in predict([transform(z) for z in sample]) if z.quire in qs and z.where in ('top_inner','body_inner')]
                if mode=='both':base=res
            else:res=base
            for where in ('top_inner','body_inner'):
                obs=[(replace(z,page=group(z)),p) for z,p in res if z.where==where and accept(z)]
                for label in ('p','k','ke'):
                    models=['k','ke','p'] if label=='p' else [label,'p']
                    rows=list(trials(obs,classes[label],models))
                    for i,m in enumerate(models):
                        output.append([ed,where,mode,label,m,*totals(rows,qs,i)])
        for wh in ('top_inner','body_inner','top_first','body_first'):
            bag=[z for z in sample if z.where==wh and z.quire in qs]
            for right in ('all','ch','other'):
                sel=[z for z in bag if right=='all' or (right=='ch')==(z.right[0]=='C')]
                for l in ('o','qo','l','y','','*'):
                    c=Counter(z.tag for z in sel if z.left==l or l=='*' and z.left not in ('o','qo','l','y',''))
                    edges.append([ed,wh,right,l or '-',*[c[k] for k in ('p','f','t','k','te','ke')]])
            for variant in ('o-others','o-qo','before_o','start','l'):
                def value(z):
                    if variant=='o-others':return int(z.left=='o')
                    if variant=='o-qo':return int(z.left=='o') if z.left in ('o','qo') else None
                    if variant=='before_o':return int(z.left.endswith('o'))
                    if variant=='start':return int(not z.left)
                    if variant=='l':return int(z.left.endswith('l'))
                for block in ('page','hand','page_after','page_right','quire_right','hand_right'):
                    def key(z):
                        k=getattr(z,block.split('_')[0])
                        if block.endswith('_after'):k+='.'+z.right[0]
                        if block.endswith('_right'):k+='.'+z.right
                        return k
                    for typ,(one,two) in [('pf',('p','f')),('tk',('t','k')),('teke',('te','ke'))]:
                        blockcounts=defaultdict(Counter)
                        for z in bag:
                            if z.tag not in (one,two) or value(z)==None:continue
                            blockcounts[key(z)][value(z),z.tag]+=1
                        pos=neg=fp=fn=0
                        for c in blockcounts.values():
                            n=sum(c.values())
                            pos+=c[1,one]*c[0,two];neg+=c[0,one]*c[1,two]
                            fp+=c[1,one]*c[0,two]/n;fn+=c[0,one]*c[1,two]/n
                        non.append([ed,wh,variant,block,typ,len(blockcounts),pos,neg,pos/(pos+neg) if pos+neg else '',fp/fn if fn else ''])
    tbl('edges','edition selection right left p f t k te ke',edges)
    tbl('sides','edition selection variant hidden by quires pages pairs wins fraction low005 high995 equal_pages noT sign_greater sign_less',output)
    tbl('pairs','edition selection signal block signs blocks concordant discordant fraction common_OR',non)
    for r in output:
        if r[0]=='ZL' and r[1]=='top_inner' and r[3]=='p' and r[4]=='k':print(r[2],r[7],round(r[9],4) if r[9] else '-')
if __name__=='__main__':run()
