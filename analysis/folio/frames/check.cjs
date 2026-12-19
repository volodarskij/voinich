const assert=require('node:assert')
class Element{
 constructor(){this.value='';this.children=[];this.classList={toggle(){},remove(){}}}
 append(...v){this.children.push(...v)}
 replaceChildren(...v){this.children=v}
 scrollIntoView(){}
 set id(k){ids[k]=this}
}
global.Option=class {constructor(k,v){this.value=v}}
const ids={}
global.document={createElement:()=>new Element(),getElementById:k=>ids[k]??=new Element()}
global.window={scrollTo(){}}
document.getElementById('book').value='ZL'
document.getElementById('mode').value='2'
eval(require('fs').readFileSync(__dirname+'/reader.html','utf8').split('<script>')[1].split('</script>')[0]+
`for(let b of ['ZL','IT']){
 B.value=b;B.onchange();assert(keys.length==5)
 for(let i=0;i<A.length;i++){P.value=String(i);P.onchange();assert(ids.list.children.length===A[i][2].length)}
 ids.example.onclick();assert(keys.length==1)
 ids.clear.onclick();assert(keys.length>3000);ids.more.onclick();assert(ids.list.children.length===60)
 P.value=String(A.findIndex(v=>v[0]=='qokedy'&&v[1]=='qokeedy'));P.onchange()
}`)
console.log('OK')
