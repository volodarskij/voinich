from dependencies import *
digest(dependencies(),'inputs.sha256')
digest([p for f in ['out','binary','trial','nulls','psalm_check'] for p in (D/f).glob('*') if p.suffix in ('.log','.tsv','.json')]+[D/'f114v.html', D/'f111r.html'],'results.sha256')
digest([p for p in D.rglob('*') if p.suffix in ('.py','.template','.cpp') and 'pilot' not in p.parts],'programs.sha256')
