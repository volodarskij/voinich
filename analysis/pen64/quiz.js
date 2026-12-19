const pack=%%CARDS%%;
let num=0,wins=0,tries=0,first=true,current,answered=false;
function shuffle(){for(let i=pack.length-1;i>0;i--){let j=Math.floor(Math.random()*(i+1));[pack[i],pack[j]]=[pack[j],pack[i]]}}
function qlabel(){ $('ncard').textContent='Пара '+(num+1)+' из '+pack.length+'  ·  Угадано '+wins+' из '+tries }
function ask(){
 current=pack[num];first=Math.random()<.5;answered=false;
 $('feedback').textContent='Лист '+current.page+' · Выберите одну запись.';
 $('forward').disabled=true;$('forward').textContent=num+1===pack.length?'Новый круг':'Следующая пара →';qlabel();
 for(let i=0;i<2;i++){
  const t=$('q'+i),type=(first===(i===0))?'sh':'ch';
  t.className=''; t.disabled=false;
  t.innerHTML='<span>__</span>'+current[type].slice(2)+' '+current[type+'Next'];
  t.onclick=()=>answer(i)
 }
}
function answer(n){
 if(answered)return;answered=true;tries++;const good=first===(n===0);wins+=Number(good);
 for(let i=0;i<2;i++){
  const t=$('q'+i),isSh=(first===(i===0)),type=isSh?'sh':'ch';
  t.disabled=true;t.className=isSh?'found':'';
  t.innerHTML=current[type]+' '+current[type+'Next']+'<small>'+(isSh?current.here:current.there)+'</small>'
 }
 $('feedback').textContent=(good?'Верно. ':'В этот раз sh в другой записи. ')+(Number(current.delta)>0?'После sh слово длиннее.':'Здесь после sh слово короче.')+' Под записью указаны строка и номер слова по ZL.';
 $('forward').disabled=false;qlabel()
}
$('forward').onclick=()=>{num++;if(num===pack.length){shuffle();num=tries=wins=0}ask()};shuffle();ask();
