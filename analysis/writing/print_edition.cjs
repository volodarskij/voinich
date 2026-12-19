/* node print_edition.cjs PRINT_HTML [optional output directory] */
const {chromium}=require('playwright'),fs=require('node:fs'),path=require('node:path');
const {pathToFileURL}=require('node:url');
const out=path.resolve(process.argv[3]||path.resolve(__dirname,'../..'));
const pdf=path.join(out,'Войнич_написание.pdf');
const options={headless:true};if(process.env.CHROMIUM)options.executablePath=process.env.CHROMIUM;
(async()=>{
 const browser=await chromium.launch(options);
 try{
 const p=await browser.newPage({offline:true});
 await p.emulateMedia({media:'print'});
 const target=pathToFileURL(path.resolve(process.argv[2]));
 await p.goto(target.href);
 const sizes=await p.evaluate(async()=>{
  await document.fonts.ready;
  await Promise.all([...document.images].map(im=>im.decode()));
  return [...document.querySelectorAll('main')].map((m,i)=>{
   const el=m.firstElementChild,room=m.clientHeight-35;
   let fs=17.7;el.style.fontSize=fs+'px';
   while(el.offsetHeight>room && fs>14.1){fs=Math.round((fs-.1)*10)/10;el.style.fontSize=fs+'px'}
   const left=room-el.offsetHeight;
   const bad=[...m.querySelectorAll('table,.labgrid,.frame,.ref')].filter(k=>k.getBoundingClientRect().right>m.getBoundingClientRect().right+1);
   return [i+1,fs,left,bad.length]
  })
 });
 console.log(sizes.map(([i,fs,l])=>i+'='+fs+'('+l+')').join(' '));
 if(sizes.some(([i,s,l,b])=>l<0||b>0)){console.log(sizes.filter(([i,s,l,b])=>l<0||b>0));throw Error('Insufficient printable space')}
 console.log('Printing',sizes.length,'pages');
 await p.pdf({path:pdf,preferCSSPageSize:true,printBackground:true,tagged:true,outline:true});
 console.log(fs.statSync(pdf).size,'bytes')
 }finally{await browser.close()}
})().catch(err=>{console.error(err.message);process.exit(1)})
