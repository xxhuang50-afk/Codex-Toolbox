// Local SVG icons, with no external fonts or network dependencies.
const paths={
 studio:'M3 3h18v18H3ZM3 9h18M10 9v12m3-4 2-3 2 1 1-3',
 magic:'M10 4c0 6-2 8-8 8 6 0 8 2 8 8 0-6 2-8 8-8-6 0-8-2-8-8ZM19 2v6m-3-3h6m-3 11v5m-2-2.5h4',
 text:'M4 7V4h16v3M12 4v16m-4 0h8',
 scatter:'M3 3v18h18M7 15h1v1H7Zm3-6h1v1h-1Zm4 3h1v1h-1Zm3-7h1v1h-1Z',
 bar:'M3 3v18h18M7 16v-5m5 5V5m5 11V8',
 flow:'M3 3h7v6H3ZM14 15h7v6h-7ZM6 9v6q0 3 3 3h5',
 undo:'M3 5v7h7M3 12l5-5a8 8 0 1 1 0 12',
 send:'m3 4 19 8-19 8 3-8Zm3 8h15',
 table:'M4 3h16v18H4Zm0 6h16M4 15h16M10 3v18',
 image:'M3 3h18v18H3Zm0 14 6-7 5 5 3-3 4 4M15 7h1v1h-1z',
 chart:'M3 3v18h18 M6 15l3-3 3 3 5-10 2 6h2',
 matrix:'M4 3h6v7H3V4q0-1 1-1Zm10 0h6q1 0 1 1v6h-7Zm7 11v6q0 1-1 1h-6v-7ZM3 14h7v7H4q-1 0-1-1Z',
 layers:'m12 3 10 5-10 5L2 8Zm-10 9 10 5 10-5M2 16l10 5 10-5',
 bookmark:'M5 21V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16l-7-5Z',
 book:'M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1Zm0 0v14',
 folder:'M3 18V6a2 2 0 0 1 2-2h5l2 3h7a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2ZM3 10h18',
 upload:'M12 16V3m-5 5 5-5 5 5M4 14v5a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-5',
 download:'M12 3v12m-5-5 5 5 5-5M3 15v4a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-4',
 sliders:'M3 6h4m4 0h10M3 12h10m4 0h4M3 18h4m4 0h10M7 4h4v4H7Zm6 6h4v4h-4Zm-6 6h4v4H7Z',
 reset:'M3 4v6h6M3 10a9 9 0 1 1 1.5 7',
 play:'m6 3 14 9-14 9Z',
 down:'m6 9 6 6 6-6',
 right:'m9 6 6 6-6 6',
 more:'M5 12h.1M12 12h.1M19 12h.1',
 x:'M6 6l12 12M6 18 18 6',
 palette:'M12 3a9 9 0 1 0 0 18c4 0-1-6 3-6h3a3 3 0 0 0 3-3 9 9 0 0 0-9-9ZM7 12h.2M10 8h.2M15 8h.2M17 11h.2',
 expand:'M3 9V4q0-1 1-1h5m6 0h5q1 0 1 1v5m0 6v5q0 1-1 1h-5m-6 0H4q-1 0-1-1v-5',
 reduce:'M9 3v6H3m12-6v6h6M3 15h6v6m6 0v-6h6',
 zoomin:'M18 10.5a7.5 7.5 0 1 0-15 0 7.5 7.5 0 1 0 15 0Zm-2 5.5 5 5M7.5 10.5h6m-3-3v6',
 zoomout:'M18 10.5a7.5 7.5 0 1 0-15 0 7.5 7.5 0 1 0 15 0Zm-2 5.5 5 5M7.5 10.5h6',
 target:'M20 12a8 8 0 1 1-16 0 8 8 0 1 1 16 0ZM12 1v5m0 12v5M1 12h5m12 0h5M12 12h.1',
 home:'M3 10 12 3l9 7v10H15v-7H9v7H3Z',
 plus:'M5 12h14m-7-7v14',
 check:'m4 12 5 5L20 6',
 edit:'M4 16 16 4l4 4L8 20H4Zm9-9 4 4',
 trash:'M3 6h18M9 6V3h6v3M5 6l1 15h12l1-15M10 10v7m4-7v7',
 info:'M22 12a10 10 0 1 0-20 0 10 10 0 1 0 20 0ZM12 11v6m0-10v.2',
 save:'M4 3h13l4 4v14H3V3h1ZM8 3v6h8V3M7 21v-8h10v8',
 copy:'M8 8h13v13H8ZM4 16H3V3h13v1'
}
export const $=id=>document.getElementById(id)
export const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
export const icon=(key,size=18)=>`<svg aria-hidden="true" width="${size}" height="${size}" data-i="${key}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${key==='more'?3:1.8}" stroke-linejoin="round" stroke-linecap="round"><path d="${paths[key]}"/></svg>`
export const tool=(id,key,label)=>`<button class="tool" id="${id}" title="${label}" aria-label="${label}">${icon(key)}</button>`
export const options=(obj,value)=>Object.entries(obj).map(([k,v])=>`<option value="${esc(k)}" ${k==value?'selected':''}>${esc(v)}</option>`).join('')
export const select=(key,label,obj,value)=>`<label>${label}<select name="${key}">${options(obj,value)}</select></label>`
export const input=(key,label,value,type='text',attrs='')=>`<label>${label}<input name="${key}" type="${type}" value="${esc(value)}" ${attrs}></label>`
export const num=(key,label,value,attrs='')=>input(key,label,value,'number','step="any" '+attrs)
export const check=(key,label,on)=>`<label class="check"><input type="checkbox" name="${key}" ${on?'checked':''}>${label}</label>`
export function fields(form){
  const result={}
  for(const e of form.querySelectorAll('[name]')){
    result[e.name]=e.type==='checkbox'?e.checked:e.type==='number'?e.value===''?null:Number(e.value):e.value
  }
  return result
}
let timeout
export function tell(msg,err=false){
  clearTimeout(timeout)
  $('toast').textContent=msg
  $('toast').classList.toggle('error',err)
  $('toast').hidden=false
  timeout=setTimeout(()=>$('toast').hidden=true,err?6000:2900)
  if($('modal').open) $('modal').appendChild($('toast'))
}
export const fail=e=>tell(e.message||String(e),true)
export async function request(url,body,blob=false){
  const file=body instanceof File
  const response=await fetch('/api/'+url,body?{method:'POST',headers:{'Content-Type':file?'application/octet-stream':'application/json'},body:file?body:JSON.stringify(body)}:{})
  if(!response.ok)throw Error((await response.json().catch(()=>({}))).detail||'操作失败，请检查参数和数据')
  return blob?response.blob():response.json()
}
export function save(name,data){
  const a=document.createElement('a')
  a.href=URL.createObjectURL(data instanceof Blob?data:new Blob([data]))
  a.download=name
  a.click()
  setTimeout(()=>URL.revokeObjectURL(a.href),10000)
}
export function csv(name,rows){
  const quote=c=>'"'+(typeof c==='string'&&/^\s*[=+@-]/.test(c)?"'":'')+String(c??'').replaceAll('"','""')+'"'
  save(name+'.csv','\ufeff'+rows.map(row=>row.map(quote).join(',')).join('\r\n'))
}
export const close=()=>$('modal').close()
export function modal(title,body,buttons='',cls=''){
  const d=$('modal')
  document.body.appendChild($('toast'))
  d.className=cls
  d.innerHTML=`<div class="modalhead"><h2>${title}</h2>${tool('close','x','关闭')}</div><div class="modalbody">${body}</div>${buttons?`<div class="modalfoot">${buttons}</div>`:''}`
  $('close').onclick=close
  d.onclose=()=>{
    if(d.open)return
    document.body.appendChild($('toast'))
    d.replaceChildren()
  }
  d.showModal()
}
export const fmt=(n,places=4)=>n==null?'—':(n!==0&&(Math.abs(n)<10**(-places)||Math.abs(n)>=1e7))?n.toExponential(3):n.toFixed(places)
export const number=n=>n.toLocaleString('en-US',{maximumFractionDigits:4})
