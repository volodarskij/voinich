"""Descriptive audit of the selected od family, denominators, joins and frames."""
from merge import info, save, corpus, single_labels, Counter, defaultdict, objects
from transfer import prose
from loci import paragraphs
import re

def frames(w):
    for m in re.finditer(r'[oe]d',w):
        yield (w[:m.start()]+'_'+w[m.start()+1:],w[m.start()])

def metadata(p):return tuple(str(info(p)[k] or '-') for k in ('section','hand','language'))

def count(ws):
    return [len(ws),sum('od' in w for w in ws),sum(w.endswith('ody') for w in ws),sum('ed' in w for w in ws),
            sum(w.endswith('edy') for w in ws),sum(w=='otedy' for w in ws),sum(w.endswith('l') for w in ws),
            sum(len(w)-1 for w in ws),sum(w.count('od') for w in ws),sum(w.count('o',0,-1) for w in ws),
            sum(w.count('d',1) for w in ws),sum(w.count('ed') for w in ws)]
def run():
    broad=[];neighbors=[];pairs=[];tests=[];label=[];counts=[];hits=[]
    obs=objects()
    for p,k,t,w in single_labels(1,''):
        for family,yes in [('od','od' in w),('ody',w.endswith('ody')),('edy',w.endswith('edy')),('otedy',w=='otedy'),('l',w.endswith('l'))]:
            if yes:label.append((family,p,k,t,w,obs.get(k,{}).get('kind','')))
    for mode in ('ZL','IT','ZL+'):
        words=prose(mode)
        prose_by=defaultdict(list); by_sheet=defaultdict(list)
        for p,ws in words.items():
            meta=metadata(p)
            prose_by[meta].extend(ws)
            if meta in [('B','2','B'),('H','2','B')]:by_sheet[meta[0],info(p)['bifolio']].extend(ws)
        for meta,ws in sorted(prose_by.items()):broad.append((mode,*meta,*count(ws)))
        for (sec,sh),ws in sorted(by_sheet.items()):counts.append((mode,sec,sh,*count(ws)))
        # Every side held out with its whole bifolio. Feature is post-selected.
        rates={s:sum('od' in w for w in ws)/len(ws) for s,ws in by_sheet.items()}
        for p,ws in words.items():
            sec,hand,lang=metadata(p)
            if (sec,hand,lang) not in [('B','2','B'),('H','2','B')]:continue
            sh=info(p)['bifolio']
            cutoff=(max(val for (a,b),val in rates.items() if b!=sh and a=='B')+
                    min(val for (a,b),val in rates.items() if b!=sh and a=='H'))/2
            n=sum('od' in w for w in ws)
            prediction='H' if n/len(ws)>cutoff else 'B'
            tests.append((mode,p,sec,sh,n,len(ws),round(n/len(ws),6),round(cutoff,6),prediction,int(prediction==sec)))
        side=defaultdict(Counter)
        for (sec,sh),ws in by_sheet.items():
            for w in ws:
                for frame,letter in frames(w):
                    side[frame][sec+letter]+=1
        for frame,c in sorted(side.items(),key=lambda z:-sum(z[1].values())):
            pairs.append((mode,frame,c['Bo'],c['Be'],c['Ho'],c['He'],int(all(c[a+'o']+c[a+'e'] for a in 'BH') and
                                                                      bool(c['Bo']+c['Ho']) and bool(c['Be']+c['He']))))
        ct=defaultdict(Counter)
        for p,k,t,ws,gaps in paragraphs(mode):
            sec,hand,lang=metadata(p)
            if (sec,hand,lang) not in [('B','2','B'),('H','2','B')]:continue
            for i,w in enumerate(ws):
                if not w:continue
                if 'od' in w:hits.append((mode,p,k,i+1,sec,w))
                for u,v in zip(w,w[1:]):ct[sec,'within'][u+v]+=1
                if i+1<len(ws) and ws[i+1]:ct[sec,'dot' if gaps[i+1]=='.' else 'other'][w[-1]+ws[i+1][0]]+=1
        for (sec,kind),c in sorted(ct.items()):
            o=sum(n for t,n in c.items() if t[0]=='o')
            d=sum(n for t,n in c.items() if t[1]=='d')
            N=sum(c.values())
            neighbors.append((mode,sec,kind,N,o,d,c['od'],c['ed'],c['ol'],round(o*d/N,4),
                              round(c['od']*N/(o*d),5) if o*d else ''))
    fields='tokens od_tokens end_ody ed_tokens end_edy otedy end_l adjacencies od_count o_before any_d_after ed_count'
    save('audit.tsv','mode section hand language '+fields,broad)
    save('audit_sheets.tsv','mode section sheet '+fields,counts)
    save('boundaries.tsv','mode section link pairs count_ox count_xd od ed ol expected_od relative',neighbors)
    save('frames.tsv','mode pattern bath_o bath_e herb_o herb_e informative',pairs)
    save('pages.tsv','mode page section sheet hits tokens rate cutoff prediction correct',tests)
    save('labels.tsv','family page line kind word object',label)
    save('instances.tsv','mode page line pos section word',hits)
if __name__=='__main__':run()
