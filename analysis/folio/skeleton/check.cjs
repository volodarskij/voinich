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
`;for(let b of ['ZL','IT']){
 B.value=b;B.onchange()
 for(let p of Object.keys(data[b])){
 P.value=p;P.onchange()
 for(let m of ['1','2']){M.value=m;M.onchange();assert(ids.text.children.length===data[b][p].length)}
 }
 for(let i=0;i<6;i++)for(let j=0;j<2;j++){
 ids.links.children[i].onclick();let [p,l]=common[i][b].split(' / ')[j].split('.')
 assert.equal(P.value,p);assert(ids.text.children.includes(ids['l'+l]))
 }
}`)
console.log('OK')
