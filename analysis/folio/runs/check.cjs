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
eval(require('fs').readFileSync(__dirname+'/matrix.html','utf8').split('<script>')[1].split('</script>')[0]+
`for(let b of ['ZL','IT']){
 el('b').value=b
 for(let k of Object.keys(data[b])){
 key=k;draw();while(!el('more').hidden)more();assert.equal(el('forms').children.length,data[b][k].length)
 }
}`)
console.log('OK')
