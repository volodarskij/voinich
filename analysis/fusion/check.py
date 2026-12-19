from experiment import *
details=[];summary=[]
for book in ('ZL','IT'):
    lines=read('grid16/'+book+'.tsv')
    grid={r['page']+'.'+r['line']:r for r in lines}
    for mode in ('row','nearest'):
        R=[r for r in read('stage29/images/lines_scored.tsv') if r['book']==book and r['map']==mode]
        for r in R:
            g=grid[r['loc']]
            details.append([book,mode,r['loc'],g['hex'],r['pf']+r['mid'],int(g['linked']),int(r['star']),r['fill'],g['words']])
        for condition in ('all','linked','break'):
            a=[r for r in R if condition=='all' or int(grid[r['loc']]['linked'])==int(condition=='linked')]
            tab=np.zeros((2,2),int)
            for r in a:tab[int(r['star']),max(int(r['pf']),int(r['mid']))]+=1
            summary.append([book,mode,condition,len(a),*tab.flatten()])
save('codes','book map address hex pf2 linked star fill text',details)
save('within','book map subset n noStarNoPF noStarPF starNoPF starPF',summary)
