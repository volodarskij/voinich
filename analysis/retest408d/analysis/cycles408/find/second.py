from display import *
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=str(exe[-1]) if exe else None)
    a=rows('slots')
    for j,g in enumerate(((14,18,27,29,30,50,56,79),(80,88,112,139,140,147,161,183),(129,152,133,158,1,25,117,175))):
        t=browser.new_page(locale='ru-RU')
        t.route('http://**/*',lambda route:route.abort())
        t.route('https://**/*',lambda route:route.abort())
        seg=[]
        for k in g:
            r=a[k-1].copy();r.update(mirror='0',clockwise='0',span='338')
            if k in (129,152):r['span']='378'
            seg.append(r)
        view(seg,t,'/tmp/follow408_%d.jpg'%j,300,285,4)
        print(j,flush=True)
        t.close()
    browser.close()
