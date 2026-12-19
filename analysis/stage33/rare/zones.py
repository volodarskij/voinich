from fetch import *
zones={'f49v':'619,380,388,2400','f69r':'945,1506,595,555','f75v':'2300,300,340,462','f76r':'168,330,180,1570','f28v':'1080,1040,630,178','f75r':'644,2908,760,190'}
if __name__=='__main__':retrieve('zones',[(p['folio']+'full',p['service']+'/'+zones[p['folio']]+'/full/0/default.jpg') for p in each() if p['folio'] in zones])
