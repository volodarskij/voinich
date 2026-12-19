"""Non-destructive viewer for angles and figure attributes."""
from rings import *
import subprocess,sys
def html(name,body):
    (B/(name+'.html')).write_text('<!doctype html><meta charset=utf-8><style>body{display:flex;flex-wrap:wrap;margin:0;font:14px Arial;background:#242821;color:white}section{overflow:hidden;position:relative;}img{position:absolute;transform-origin:0 0;}small{position:absolute;z-index:2;background:#243030cd;padding:3px;left:8px;top:8px;color:white;font:16px monospace}span{position:absolute;z-index:2;display:block;padding:1px;color:#114775;background:#ffffffa8;font:13px Arial}</style>'+body)
def shot(name,w,h):
    result=subprocess.run(['chromium','--headless','--disable-background-networking','--no-sandbox','--disable-gpu','--disable-dev-shm-usage','--user-data-dir=/tmp/ms41chromium','--window-size=%d,%d'%(w,h),'--screenshot=/tmp/ms41'+name+'.png','--virtual-time-budget=4800',(B/(name+'.html')).as_uri()],capture_output=True,timeout=60)
    if result.returncode:print(result.stderr[-800:]);raise SystemExit(result.returncode)
def section(oid,w,h,z,angle,x,y,title,marks=''):
    url='../stage38/numbers/ordinal/scans/'+oid+'.jpg'
    return f'<section style="width:{w}px;height:{h}px"><small>{title}</small><img src="{url}" style="transform:translate({w/2}px,{h/2}px) scale({z}) rotate({-angle}rad) translate({-x}px,{-y}px)">{marks}</section>'
def panels():
    for j in range(3):
        body=''
        for p,oid,(x,y),rs in list(geometry())[j*4:j*4+4]:
            w=735;h=735;z=330/(max(rs)+100)
            marks=''
            for k in range(12):
                a=k*math.pi/6
                marks+=f'<span style="left:{w/2+332*math.sin(a)}px;top:{h/2-332*math.cos(a)}px">{k}</span>'
            body+=section(oid,w,h,z,0,x,y,p+' '+str(rs),marks)
        name='overview'+str(j)
        html(name,body)
        if 'show' in sys.argv:shot(name,w*2,h*2)
if __name__=='__main__':panels()
