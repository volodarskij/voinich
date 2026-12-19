"""Follow-up check using the first two regular entries per panel. No paragraph flags used."""
from extract import readtab,write,Counter,defaultdict
def run():
    data=readtab("layout.tsv")
    pairs=[];out=[]
    for src in ['ZL','IT']:
        seq=defaultdict(list)
        for a in data:
            if a['src']==src and a['tag'] in ['P0','P1']:seq[a['panel']].append(a)
        for k,sub in seq.items():
            if len(sub)<2:continue
            u,v=sub[:2]
            pairs.append(dict(src=src,panel=k,sheet=u['sheet'],hand=u['hand'],first=u['locus'],second=v['locus'],
                first_pf=u['has_pf'],second_pf=v['has_pf'],first_later=u['pf_after_first'],second_later=v['pf_after_first']))
        for region in ['all','1','2','3','4','5']:
            for metric in ('pf','later'):
                sample=[d for d in pairs if d['src']==src and (region=='all' or d['hand']==region)]
                y=Counter((d['first_'+metric]+d['second_'+metric]) for d in sample)
                by_sheet=defaultdict(int)
                for d in sample:
                    by_sheet[d['sheet']]+=int(d['first_'+metric])-int(d['second_'+metric])
                out.append(dict(src=src,hand=region,metric=metric,panels=len(sample),first=y['11']+y['10'],second=y['11']+y['01'],
                    first_only=y['10'],second_only=y['01'],both=y['11'],neither=y['00'],sheets=len(by_sheet),
                    first_more=sum(v>0 for v in by_sheet.values()),second_more=sum(v<0 for v in by_sheet.values()),
                    tied=sum(v==0 for v in by_sheet.values())))
    write('top_panels.tsv',pairs);write('top_check.tsv',out)
if __name__=="__main__":run()
