from display import *
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=str(exe[-1]) if exe else None)
    a=rows('control_refs')
    t=browser.new_page(locale='ru-RU')
    t.route('http://**/*',lambda route:route.abort())
    t.route('https://**/*',lambda route:route.abort())
    for r in a:r.update(mirror='0',clockwise='0',kind='',span='26')
    view(a,t,'/tmp/arches408.jpg',180,78,6)
    t.close();browser.close()
