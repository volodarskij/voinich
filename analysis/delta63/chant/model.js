'use strict';
function arrange(inputs, mask) {
  const result = {};
  for (const [line, words] of Object.entries(inputs)) {
    const row = words.map(list => list.map(s => s.slice()));
    if (line === '46' && mask[0]==='1') row.splice(1,2,row[1].concat(row[2]));
    if (line === '47' && mask[1]==='1') row.splice(8,2,row[8].concat(row[9]));
    if (line === '48' && mask[2]==='1') row.splice(1,2,row[1].concat(row[2]));
    result[line] = row;
  }
  return result;
}
function decode(data,mask,method,ref,modified=false) {
  const rows=arrange(data.rows,mask),result=[],trace=[], key={...data.key};
  if(modified)key.s='e';
  for(let n=49;n>=46;n--){
    if(method==='paired'||method==='keep_excess'){
      if(n%2===0)continue;
    }else if(method==='all' && n===46)continue;
    const line=rows[n], above=rows[n-1]||[];
    for(let i=line.length-1;i>=0;i--){
      const lower=line[i], upper=above[i]||[];
      let common=0;
      const direct=method==='direct';
      const noPair=!direct&&!upper.length&&method!=='keep_excess';
      if(!direct)while(common<Math.min(lower.length,upper.length)&&
        lower[lower.length-common-1][0]===upper[upper.length-common-1][0])common++;
      const part=noPair?[]:lower.slice(0,lower.length-common),isStart=n===49&&i===4;
      trace.push({line:n,col:i+1,lower,upper,part,common,noPair,isStart});
      for(let j=part.length-1;j>=0;j--){
        const [orig,box,id]=part[j];
        const c=modified&&id==='47.9.1'?'s':orig;
        result.push({orig,c,box,id,label:n+'.'+(i+1)+'.'+(j+1),n,value:key[c]||'?'});
      }
    }
  }
  const left=result.findIndex(e=>e.id==='49.5.4');
  if(left===-1)throw Error('Missing start');
  const current=result.slice(left);
  const target=data.targets[ref].replaceAll(' ','');
  const sequence=current.map(r=>r.value).join('');
  const conflict=current.findIndex((r,i)=>i<target.length&&r.value!==target[i]);
  return {current,sequence,target,conflict,trace,rows,key};
}
if(typeof module!=='undefined')module.exports={arrange,decode};
