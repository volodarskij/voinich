from pathlib import Path
import zipfile,json,csv,statistics
B=Path(__file__).resolve().parent
import sys
sys.path.insert(0,str(B.parents[1]/'stage38'))
sys.dont_write_bytecode=True
import iv
zl={r.name:r for r in iv.read()}
rows=[]
with zipfile.ZipFile(B.parents[1]/'stage30/refs/explorer.zip') as z:
    for name in sorted(z.namelist()):
        if not name.startswith('data/v1/folio/') or not name.endswith('.json'):continue
        fol=json.loads(z.read(name))
        words=fol['words']; lines=fol['lines']
        for left,right in zip(fol['glyphs'],fol['glyphs'][1:]):
            if left[1]!='y' or right[1]!='t' or not left[2] or not right[2]:continue
            u,v=words[left[0]],words[right[0]]
            if u[1]!=v[1] or lines[u[1]][1]!='P':continue
            addr,ii=u[0].rsplit('.w',1); i=int(ii)-1
            r=zl.get(addr)
            if r is None or i>=len(r.words) or r.words[i]!=u[3]:continue
            if u==v:typ='within'
            else:
                if i>=len(r.cuts) or r.words[i+1]!=v[3] or right[0]!=left[0]+1:continue
                if r.cuts[i] not in '.,':continue
                typ='dot' if r.cuts[i]=='.' else 'doubt' 
            rows.append([fol['hand'],u[0],v[0],u[3],v[3],typ,right[2][0]-left[2][2],left[3],right[3]])
with (B/'gaps.tsv').open('w') as f:
    wr=csv.writer(f,delimiter='\t',lineterminator='\n');wr.writerow('hand left right eva1 eva2 class gap tier1 tier2'.split());wr.writerows(rows)
with (B/'distance.tsv').open('w') as f:
    wr=csv.writer(f,delimiter='\t',lineterminator='\n');wr.writerow('hand tiers class n median le4'.split())
    for hand in ('1','all'):
        for tiers in ('all','T1+TA'):
            for typ in ('within','dot','doubt'):
                gp=[r[6] for r in rows if (str(r[0])==hand or hand=='all') and r[5]==typ and (tiers=='all' or set(r[7:])<={'T1','TA'})]
                if gp:wr.writerow([hand,tiers,typ,len(gp),statistics.median(gp),sum(x<=4 for x in gp)])
