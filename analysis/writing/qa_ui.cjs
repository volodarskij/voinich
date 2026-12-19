/* Optional Playwright regression tests. No network. Put screenshots in the supplied directory. */
const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('node:fs'),
 path=require('node:path'),{pathToFileURL}=require('node:url');
const out=path.resolve(process.argv[2]||'.'),mode=process.argv[3]||'overview';
const target=pathToFileURL(path.resolve(__dirname,'../../Войнич_написание.html')).href;
const options={headless:true};
if (process.env.CHROMIUM) options.executablePath=process.env.CHROMIUM;
(async()=>{
 const browser=await chromium.launch(options);
 try{
 const p=await browser.newPage({viewport:{width:1350,height:950},offline:true});
 p.setDefaultTimeout(7500);
 let errors=[],network=[];
 p.on('pageerror',e=>{errors.push(e.message);console.error(String(e.stack).slice(0,400))});
 p.on('request',r=>{if(!/^(?:file|data):/.test(r.url()))network.push(r.url())});
 p.on('console',m=>{if(m.type()==='error')console.log(m.text().slice(0,180))});
 await p.goto(target);
 const view=async(width,height)=>p.setViewportSize({width,height});
 const show=async(page)=>{
  await p.evaluate(k=>{history.replaceState(null,'','#'+k);render()},page);
  await p.evaluate(()=>new Promise(res=>requestAnimationFrame(()=>requestAnimationFrame(res))));
 };
 const shot=async(name)=>p.screenshot({path:path.join(out,'atlas-'+name+'.png')});
 const summary=async()=>p.evaluate(()=>[document.title,document.body.scrollWidth,document.querySelectorAll('main img').length,document.querySelectorAll('a').length]);
 console.log(await summary());
 if(mode==='overview'){
  await shot('home');
  for(const [hash,name] of [['panel/f26r','page'],['lab/core','core'],['read/2','reader'],['order/20/LD14','order'],['hands','hands']]){
   await show(hash);console.log(await summary());await shot(name)
  }
  await view(390,852);await show('home');await shot('phone');await show('lab/17');await shot('phone17');
 }
 if(mode==='bulk'){
  const pages=await p.evaluate(()=>[
    'home','panels','lab','lab/core','lab/c14','lab/matrix','lab/compare','lab/compare/9B/9C','lab/compare/1B/16A','order/book','order/pairs','order/mates','order/mates/noncentral/IT/orders/joint',
    'hands/lines/ZL/later','hands/lines/IT/pf','search/f26r','search/пергамен','search/f112r.1','search/McCrone','search/13','evidence','sources',
    ...D.chapters.map(x=>'read/'+x.id),...Object.keys(sections).map(k=>'photos/'+k),
    ...D.fields.map(x=>'lab/'+x.sample),...D.elements.map(x=>'lab/el/'+x.symbol),
    ...handsTabs.map(x=>'hands/'+x[0]),
    ...D.order_outlines.flatMap(x=>['IT','ZL'].flatMap(s=>['words','triples'].map(m=>'order/'+x.quire+'/'+x.version+'/'+s+'/'+m))),
    ...D.panels.map(x=>'panel/'+x.panel),...D.evidence.map(x=>'observation/'+x.id)
  ]);
  console.log('Routes',pages.length);
  for (const [w,h] of [[360,836],[1280,920]]){
   await view(w,h);
   const report=await p.evaluate(async hashList=>{
    const over=[],bad=[],links=new Set(),img=new Set();
    for(const k of hashList){
     try {
      history.replaceState(null,'','#'+k);render();
      if(document.body.scrollWidth>window.innerWidth+1){
       const offenders=[...main.querySelectorAll('*')].filter(el=>!el.closest('.flow,.scroll,.sidebar')&&el.getBoundingClientRect().right>innerWidth+2).slice(0,3).map(el=>el.tagName+'.'+el.className+' '+el.innerText.slice(0,25));
       over.push([k,document.body.scrollWidth,offenders])
      }
      if(!main.querySelector('h1')||/\b(undefined|NaN|object Object)\b/.test(main.innerText))bad.push([k,'invalid values']);
      for(const b of main.querySelectorAll('button[data-act=zoom]')){img.add(b.dataset.key);if(!photoBy[b.dataset.key])bad.push([k,b.dataset.key])}
      for(const a of main.querySelectorAll('a[href^="#"]')){
       const [p,arg]=a.getAttribute('href').slice(1).split('/');
       if(!Object.hasOwn(pages,p)||(p==='panel'&&!Object.hasOwn(P,arg)))bad.push([k,a.href])
       links.add(a.getAttribute('href'))
      }
     } catch(e){bad.push([k,String(e.stack).slice(0,160)])}
    }
    return {over,bad,links:links.size,photos:img.size}
   },pages);
   console.log(w,report.over.length,report.bad.length,report.links,report.photos,JSON.stringify(report.bad.slice(0,6)),JSON.stringify(report.over.slice(0,7)));
   if(report.bad.length||report.over.length)errors.push('route issues')
  }
  const stat=await p.evaluate(async()=>{
    const seen=new Set(),wrong=[];
    for(const x of photos){
     if(seen.has(x.image))continue;seen.add(x.image);
     let im=new Image();im.src=srcImg(x.image);await im.decode();
     if(!im.naturalHeight||!im.naturalWidth)wrong.push(x.id);
    }
    return [seen.size,wrong]
  });
  assert.equal(stat[0],Object.keys(await p.evaluate(()=>Object.fromEntries(Object.keys(IM).map(k=>[k,1])))).length);
  assert.deepEqual(stat[1],[]);console.log('Decoded images',stat[0]);
 }
 if(mode==='behavior'){
  const routes=async()=>p.evaluate(()=>location.hash);
  async function jump(sel,hash){
   await p.locator(sel).first().click();
   await p.waitForFunction(t=>decodeURIComponent(location.hash)===t,hash);
   await p.waitForTimeout(70)
  }
  await p.fill('#seek','f26r');
  await p.press('#seek','Enter');
  await jump('main .tile[href="#panel/f26r"]','#panel/f26r');
  assert.equal(await p.locator('.mark a').count(),6);
  await jump('.mark a[href="#lab/1"]','#lab/1');
  await p.click('main button.viewimg');
  await p.waitForSelector('dialog[open] .inset .box');
  await shot('modal1');
  await p.click('[data-act=frame]');
  assert.equal(await p.locator('.zoomcanvas .box').isVisible(),false);
  await p.click('[data-act=enlarge]');
  assert.equal(await p.locator('.zoomcanvas .zoom').count(),1);
  await p.keyboard.press('ArrowRight');
  assert.match(await p.textContent('#modalTitle'),/№ 2 /);
  await p.keyboard.press('Escape');
  await jump('nav a[href="#panels"]','#panels');
  await p.selectOption('#filters select[name=flag]','msi');
  assert.equal(await p.locator('#results .tile').count(),10);
  await p.selectOption('#filters select[name=flag]','c14');
  assert.equal(await p.locator('#results .tile').count(),12);
  await p.locator('[data-act=reset]').click();
  await p.fill('#filters input','f86v');
  assert.equal(await p.locator('#results .tile').count(),4);
  await p.click('[data-act=reset]');
  await p.click('button[data-act=pg][data-key="2"]');
  assert.match(await p.textContent('#results .summary'),/Страница 2/);
  const old=await p.locator('#results .tile').first().getAttribute('href');
  await jump('#results .tile',old);await p.goBack();await p.waitForSelector('#results .tile');
  assert.match(await p.textContent('#results .summary'),/Страница 2/);
  await show('order/20/LD14');
  await jump('.card a[href^="#order/20/104-105"]','#order/20/104-105-106-107-108-103/ZL/words');
  assert.equal(await p.locator('.metrics .number').count(),4);
  const orders=await p.evaluate(()=>{
   let ok=0;
   for(const t of D.order_trials.filter(t=>t.part==='all')){
    const nodes=orderExperiment(t.quire,t.order.replaceAll(' ','-'),t.src,t.unit,0);
    if(nodes.includes('>'+t.rank+' / 120<')&&nodes.includes('>'+fixed(t.avg)+'<'))ok++
   }
   return ok
  });
  assert.equal(orders,960);
  console.log('Ranked',orders);
  await show('panels/flag/lab');
  assert.equal(await p.locator('#results .tile').count(),8);
  await show('panel/f70v1');assert.equal(await p.locator('.mark a').count(),2);
  await show('lab/16');assert.equal(await p.locator('main .box').count(),0);
  await show('hands/base');await p.fill('#filters input','f54v');
  assert.equal(await p.locator('#results tbody tr').count(),12);
  await view(376,824);
  await show('panel/f112r');
  await p.locator('main .album [data-act=zoom]').first().click();
  await p.waitForSelector('dialog[open] .inset .box');
  await shot('phoneModal');
  await p.click('[data-act=close]');
  await show('lab/el/Cu');
  assert.equal(await p.locator('main tbody tr').count(),24);
  await show('sources');
  await p.fill('#filters input','McCrone');assert((await p.locator('.entry').count())>3);
  await show('evidence/ref/LD26');assert((await p.locator('#results .entry').count())>=7);
  await show('photos/margins');
  await p.selectOption('#filters select[name=type]','Месяцы');
  assert.equal(await p.locator('#results .album').count(),12);
  await show('lab/c14');await shot('phoneCarbon');
  await show('search/'+encodeURIComponent('"><img src=x onerror=alert(1)>'));assert.equal(await p.locator('main img').count(),0);
 }
 if(mode==='mates'){
  for (const w of [320,390,768,1280]){
   await view(w,840);
   const report=await p.evaluate(()=>{
    let n=0,problems=[];
    for (const x of D.mates_summary.filter(x=>x.test!=='separate')){
     const route=['order','mates',x.mode,x.src,x.parser,x.test].join('/');
     history.replaceState(null,'','#'+route);render();
     const value=main.querySelector('.metrics .number')?.innerText;
     const picks=main.querySelectorAll('tbody tr').length;
     if(picks!==+x.n||value!==x.correct+' / '+x.n||document.body.scrollWidth>window.innerWidth+1)
      problems.push([route,value,picks,document.body.scrollWidth]);
     n++;
    }
    return {n,problems}
   });
   console.log(w,report.n,'modes',report.problems.length,'issues',JSON.stringify(report.problems.slice(0,3)));
   if(report.problems.length||report.n!==40)errors.push('mate prediction');
   await show('order/mates');if(w===390||w===1280)await shot('mates'+w);
  }
  await show('panel/f116v');await p.locator('a[href="#lab/16"]').first().click();await p.waitForSelector('main h1');
  await p.waitForFunction(()=>location.hash==='#lab/16');
  assert.equal(await p.locator('main .box').count(),0);
  await show('lab/17');assert.ok(await p.locator('main .box').count()>0);
 }
 if(mode==='measure'){
  const stats=await p.evaluate(()=>{
   const errors=[],box=document.createElement('div');
   let count=0,comparisons=0;
   for (const a of D.mccrone_eds)for(const b of D.mccrone_eds){
    box.innerHTML=compareSpectra(a.fig,b.fig);
    const trs=box.querySelectorAll('tbody tr');
    if(trs.length!==D.elements.filter(v=>a[v.symbol+'_wt_pct']||b[v.symbol+'_wt_pct']).length)errors.push('count');
    for(const tr of trs){
     const key=tr.querySelector('td a').textContent+'_wt_pct',x=a[key],y=b[key];
     const delta=tr.lastElementChild.textContent;
     if(!x||!y){if(delta!=='—')errors.push('missing')}
     else{
      if(Math.abs(Number(delta.replace('−','-').replace(',','.'))-(+y-+x))>1e-8)errors.push([a.fig,b.fig,key,delta]);
      comparisons++;
     }
    }
    count++
   }
   return {count,comparisons,errors:errors.slice(0,6)}
  });
  console.log(stats);assert.equal(stats.count,900);assert.equal(stats.errors.length,0);
  for (const w of [320,375,768,1280]){
   await view(w,930);
   await show('lab/compare');
   await p.selectOption('select[data-eds="0"]','9B');
   await p.waitForFunction(()=>location.hash==='#lab/compare/9B/6B');
   await p.selectOption('select[data-eds="1"]','9C');
   await p.waitForFunction(()=>location.hash==='#lab/compare/9B/9C');
   await p.waitForSelector('a[href="#lab/compare/9C/9B"]');
   assert.equal(await p.locator('.spTable tbody tr').first().locator('td').last().textContent(),'+0,09');
   assert.equal(await p.locator('.spTable tbody tr').nth(1).locator('td').last().textContent(),'−3,17');
   await p.locator('a[href="#lab/compare/9C/9B"]').first().click();
   await p.waitForFunction(()=>location.hash==='#lab/compare/9C/9B');
   await p.waitForSelector('.spTable tbody');
   const m=await p.evaluate(()=>[innerWidth,document.body.scrollWidth]);
   assert.equal(m[0],m[1]);
   assert.equal(await p.locator('.spTable').evaluate(table=>table.scrollWidth<=table.clientWidth+1),true);
   await shot('spectra'+w);
   if(w===375){await p.locator('.spTable').scrollIntoViewIfNeeded();await shot('spectraSmall')}
  }
 }
 /* NEXT */
 assert.equal(errors.length,0);assert.equal(network.length,0);
 console.log('OK',mode)
 }finally{await browser.close()}
})().catch(e=>{console.error(String(e.stack).slice(0,1600));process.exit(1)})
