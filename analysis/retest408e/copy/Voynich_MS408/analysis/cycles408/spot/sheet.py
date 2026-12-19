from pathlib import Path
import sys
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'find'))
from display import view,sync_playwright,exe,rows as find_rows
from pick import rows
def snap(ids):
    cards=rows('cards')+rows('extra_cards')
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(exe[-1]) if exe else None)
        t=browser.new_page(locale='ru-RU')
        t.route('http://**/*',lambda route:route.abort())
        t.route('https://**/*',lambda route:route.abort())
        if ids:
            for j in range(0,len(ids),8):
                sub=[]
                for idx in ids[j:j+8]:
                    r=cards[int(idx)-1].copy()
                    r.update(mirror='0',clockwise='0',span='357')
                    sub.append(r)
                view(sub,t,'/tmp/spot408b_%d.jpg'%(j//8),318,294,4)
        else:
            for k in [*range(0,141,25),*range(141,len(cards),25)]:
                view(cards[k:min(k+25,141) if k<141 else k+25],t,'/tmp/spot408a_%03d.jpg'%(k+1),208,205,5)
                print(k+1,flush=True)
        t.close()
        browser.close()
if __name__=='__main__':snap(sys.argv[1:])
