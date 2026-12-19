"""Cross-index a manual digest of WR #table with the Yale IIIF facets."""
from extract import readtab,write,Path,sha256,sys,Counter,re,ROOT
def run(base):
    panels={p['panel']:p for p in readtab('panels.tsv')}
    scans={p['oid']:p for p in readtab('scans.tsv')}
    notes=readtab("margin_notes.tsv")
    table=(base/'writing.html').read_text(encoding="utf-8",errors="replace").split('ID="table"')[1].split('</TABLE>')[0]
    pairs=re.findall(r'>(f\d+[rv]\d?)</A></TD>\s*<TD>([A-Z]{3})</TD>',table)
    assert pairs==[(r['panel'],r['type']) for r in notes], (len(pairs),len(notes))
    print(len(notes),'marks on',len(set(a['panel'] for a in notes)),'panels',Counter(r["type"] for r in notes))
    rows=[];urls={}
    for i,r in enumerate(notes):
        key='A'+str(i+1).zfill(2)
        m=panels[r['panel']];oid=m['oids'];scan=scans[oid]
        x,y,w,h=[int(r[k]) for k in ('cx','cy','width','height')]
        left=max(0,min(x-w//2,int(scan['width'])-w))
        top=max(0,min(y-h//2,int(scan['height'])-h))
        box=','.join(map(str,[left,top,w,h]))
        size="full" if w<=900 else "900,"
        url=f"https://collections.library.yale.edu/iiif/2/{oid}/{box}/{size}/0/default.jpg"
        img='ymarg_'+key+'.jpg';urls[img]=url
        rows.append(dict(id=key,panel=r['panel'],type=r['type'],reading=r["reading"],note=r["note"],
            hand_context=m['hand'],currier_context=m['currier'],sheet=m['sheet'],msi=m['msi'],
            oid=oid,geometry=box,roi=url,image=img,refs='WR Y3 '+r['refs']))
    write('margins.tsv',rows)
    if all((base/fn).exists() for fn in urls):
        write('margin_images.tsv',[dict(filename=fn,url=url,sha256=sha256((base/fn).read_bytes()).hexdigest()) for fn,url in urls.items()])
    group=[r for r in rows if r['type']=='COL']
    print('COL',len(group),'panels',len(set(a['panel'] for a in group)),Counter(r["sheet"] for r in group),Counter((r["hand_context"],r["currier_context"]) for r in group))
    print('Q1–4',Counter((a["hand"],a['currier']) for a in panels.values() if int(a["quire"])<5))
    print('Botanical',Counter((a["hand"],a['currier']) for a in panels.values() if a['theme']=='растения'))
    print('Pharmaceutical',Counter((a["hand"],a['currier']) for a in panels.values() if a['theme']=='аптечные рисунки'))
    print('WR sha256',sha256((base/'writing.html').read_bytes()).hexdigest())
if __name__=="__main__":run(Path(sys.argv[1]))
