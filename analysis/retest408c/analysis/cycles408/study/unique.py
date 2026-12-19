from factor import *
from residual import parses
def run():
    pools=groups()|dict(mixed());report=[];answers=[]
    if '--continue' in sys.argv and (HERE/'unique_summary.tsv').is_file():
        report=[tuple(z.values()) for z in read('unique_summary.tsv')]
        answers=[tuple(z.values()) for z in read('unique_cuts.tsv')]
    examples=read('factor_cuts.tsv')
    for src in ['agree','one','ZL','IT','paper','noiseZL','noiseIT','positive']:
        for grouped in ([True,False] if src=='agree' else [src!='positive']):
            for mode in ('free','profile'):
                job=(src,'glyphs' if grouped else 'letters',mode)
                if any(v[:3]==job for v in report):continue
                old={r['code']:(r['left'],r['right']) for r in examples if (r['set'],r['units'],r['model'])==job and r['left']}
                freq=Counter(units(w,grouped) for w in pools[src].values())
                start=time.monotonic()
                scores,z=problem(freq,caps(grouped) if mode=='profile' else None,limit=480,unique=True)
                assert parses(z)==0
                print(*job,parses(old),*scores,round(time.monotonic()-start,2),flush=True)
                report.append((*job,parses(old),*scores))
                for w,n in sorted(freq.items()):answers.append((*job,w,n,*z.get(w,('',''))))
                table('unique_summary.tsv','set units model old_excess types n can_split split_types covered left right objective bound proven',report)
                table('unique_cuts.tsv','set units model code n left right',answers)
if __name__=='__main__':run()
