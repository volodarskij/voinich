"""Generate a temporary offline page for interaction checks in a browser."""
from pathlib import Path
import sys
doc=Path(__file__).with_name('pen.html').read_text(encoding='utf-8')
extra="""<script>
window.addEventListener('load',()=>{
 function assert(v){if(!v)throw Error('check failed')}
 try{
 assert(img.naturalWidth===2793 && pack.length===245);
 for(const d of [0,1]){
 $(d?'next':'word').click();
 for(let i=0;i<4;i++){ $('e'+i).click(); assert($('value').textContent.startsWith(data[4*d+i].txt)); assert($('e'+i).getAttribute('aria-pressed')==='true') }
 }
 $('word').click(); $('s').click(); $('two').click(); assert($('value').textContent==='sheedy   →   0');
 for(let i=0;i<pack.length;i++){
 assert($('forward').disabled);
 $('q'+(first?0:1)).click();assert(wins===i+1 && !$('forward').disabled);
 $('forward').click()
 }
 assert(tries===0 && num===0);
 $('next').click(); $('e2').click();
 assert(document.documentElement.scrollWidth<=window.innerWidth);
 document.title="PEN64_PASS";document.querySelector('header span').textContent=document.title;
 }catch(e){document.querySelector('header span').textContent='PEN64_FAIL '+e.message;document.title='PEN64_FAIL'}
})
</script>"""
Path(sys.argv[1]).write_text(doc.replace('</html>',extra+'</html>'))
