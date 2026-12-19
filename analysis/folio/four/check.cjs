const assert=require('node:assert')
class Element{
 constructor(){this.style={};this.value='';this.children=[];this.classList={toggle(){},remove(){}}}
 append(...v){this.children.push(...v)}
 replaceChildren(...v){this.children=v}
 scrollIntoView(){}
 set id(k){ids[k]=this}
}
global.Option=class {constructor(k,v){this.value=v}}
const ids={}
global.document={createElement:()=>new Element(),getElementById:k=>ids[k]??=new Element()}
global.window={scrollTo(){}}
document.getElementById('b').value='ZL'
document.getElementById('mode').value='2'
document.getElementById('c').value='0'
eval(require('fs').readFileSync(__dirname+'/reader.html','utf8').split('<script>')[1].split('</script>')[0]+
`for(let b of ['ZL','IT']){
 B.value=b;C.value='0';init()
 for(let p of Object.keys(d[b]))for(let k=0;k<24;k++){
 P.value=p;C.value=String(k);render()
 assert.equal(el('bits').textContent.split(' ').length,d[b][p].length)
 }
}`)
console.log('OK')
