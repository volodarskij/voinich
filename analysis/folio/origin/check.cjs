const assert=require('node:assert')
class Element {
 constructor(){this.value='';this.children=[];this.classList={add(){},remove(){}}}
 append(e){this.children.push(e)}
 replaceChildren(...v){this.children=v}
 scrollIntoView(){}
}
global.Option=class {constructor(k,v){this.value=v}}
const ids={}
global.document={createElement:()=>new Element(),getElementById:k=>ids[k]??=new Element()}
document.getElementById('book').value='ZL'
eval(require('fs').readFileSync(__dirname+'/map.html','utf8').split('<script>')[1].split('</script>')[0])
assert(ids.detail.innerHTML.includes('f81r.15.w4'))
ids.detail.children.at(-1).onclick()
assert(ids.detail.innerHTML.includes('f81r.9.w3'))
ids.book.value='IT';ids.book.onchange()
ids.page.value='f108r';ids.page.onchange()
document.getElementById('find').value='qokeedy';ids.next.onclick()
assert(ids.detail.innerHTML.includes('qokeedy'))
console.log('OK')
