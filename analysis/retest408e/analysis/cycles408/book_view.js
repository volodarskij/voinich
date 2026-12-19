const sheets=[...document.querySelectorAll('article')];
function place(img){
 const st=img.dataset,ratio=img.parentElement.getBoundingClientRect().width/+st.span;
 img.style.transform=`scale(${ratio}) rotate(${st.angle}deg) translate(${-st.x}px,${-st.y}px)`;
}
async function loadSheet(i){
 const imgs=[...sheets[i].querySelectorAll('img[data-src]')];
 await Promise.all(imgs.map(async img=>{if(!img.hasAttribute('src'))img.src=img.dataset.src;await img.decode();place(img)}));
}
function inspect(){
 return sheets.map(a=>{
   const main=a.querySelector('main').getBoundingClientRect(), footer=a.querySelector('footer').getBoundingClientRect();
   const bad=[...a.querySelectorAll('div,td,p,figcaption')].filter(k=>k.clientWidth&&k.scrollWidth-k.clientWidth>2&&!k.classList.contains('frame')).map(k=>k.tagName+' '+k.className+' '+k.textContent.slice(0,20));
   return [a.id,Math.round(footer.top-main.bottom),bad];
 });
}
if(!location.search.includes('proof')){
 const observer=new IntersectionObserver(events=>events.forEach(e=>{if(e.isIntersecting)loadSheet(sheets.indexOf(e.target))}),{rootMargin:'500px 0px'});
 sheets.forEach(a=>observer.observe(a));
 window.onbeforeprint=()=>sheets.forEach((a,i)=>loadSheet(i))
}
