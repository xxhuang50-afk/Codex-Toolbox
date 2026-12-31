import {createViewer} from './viewer.js'
import {STLLoader} from './vendor/STLLoader.js'
import {unzipSync} from './unzip.js'
const $=id=>document.getElementById(id)
fetch('/api/health').then(r=>r.json()).then(a=>$('session-device').hidden=!a.localSession).catch(()=>{})
$('session-save').onclick=async()=>{
  const ip=$('session-ip').value.trim()
  if(ip&&!confirm('仅向自己的 MP Voxel 读取状态。确认地址 '+ip+'？'))return
  try{
   const r=await fetch('/api/device-session',{method:'POST',headers:{'X-Voxel-Studio':'1','Content-Type':'application/json'},body:JSON.stringify({ip,reviewed:true})})
   const a=await r.json()
   if(!r.ok)throw Error(a.error||'请检查设备地址')
   if(ip)$('refresh-device').click()
   else $('device-status').textContent='本次连接已清除'
  }catch(e){$('device-status').textContent=e.message}
}
let viewer,mesh,fileName,stl,dimensions='',integrity=''
function pointsFromOBJ(data){
 const v=[],result=[]
 for(const raw of data.split(/\r?\n/)){
  const [kind,...values]=raw.split('#')[0].trim().split(/\s+/)
  if(kind==='v')v.push(values.slice(0,3).map(Number))
  if(kind==='f'){
   if(values.length<3||values.length>4)throw Error('请先将 OBJ 多边形三角化')
   const p=values.map(x=>{const i=Number(x.split('/')[0]);if(!i||!Number.isInteger(i))throw Error('OBJ 索引错误');return v[i<0?v.length+i:i-1]})
   for(let i=1;i<p.length-1;i++)result.push(...p[0],...p[i],...p[i+1])
  }
 }
 return result
}
function pointsFrom3MF(data){
 let size=0
 const files=unzipSync(new Uint8Array(data),{filter:f=>{
  if(!/\.model$/i.test(f.name))return false
  size+=f.originalSize
  if(size>20000000)throw Error('3MF 模型过大')
  return true
 }})
 if(Object.keys(files).length!==1)throw Error('请选择单个 3MF 模型')
 const xml=new TextDecoder().decode(Object.values(files)[0])
 if(/<!DOCTYPE|<!ENTITY/i.test(xml))throw Error('无效 3MF')
 const d=new DOMParser().parseFromString(xml,'application/xml')
 if(d.querySelector('parsererror,components,[transform]')||d.querySelectorAll('mesh').length!==1||d.querySelectorAll('build item').length!==1)throw Error('当前仅支持单一网格、不带装配变换的 3MF。请另存 STL')
 const factor={millimeter:1,inch:25.4,meter:1000,centimeter:10,micron:.001,foot:304.8}[d.documentElement.getAttribute('unit')||'millimeter']
 const pts=[...d.querySelectorAll('vertex')].map(v=>['x','y','z'].map(n=>Number(v.getAttribute(n)??NaN)*factor)),out=[]
 for(const t of d.querySelectorAll('triangle'))for(const k of ['v1','v2','v3'])out.push(...pts[Number(t.getAttribute(k)??NaN)])
 return out
}
function audit(p){
 if(!p.length||p.length%9||p.length>9000000||!p.every(n=>isFinite(n)&&Math.abs(n)<1e7))throw Error('网格无效或超过 100 万个三角面')
 if(p.length>900000)return '大型网格未检查边连接'
 const edges=new Map()
 for(let i=0;i<p.length;i+=9){
  let v=[0,3,6].map(o=>[p[i+o],p[i+o+1],p[i+o+2]].join(','))
  for(let k=0;k<3;k++){
   let e=[v[k],v[(k+1)%3]].sort().join(':')
   edges.set(e,(edges.get(e)||0)+1)
  }
 }
 const bad=[...edges.values()].filter(n=>n!==2).length
 return bad?'有 '+bad+' 条非双面共边，请复核':'边连接检查通过，未检查自交'
}
async function redraw(){
 $('stlSave').disabled=true
 if(!mesh)return
 let scale=+$('zoomMesh').value/100,a=+$('rotMesh').value*Math.PI/180
 if(!(scale>0&&scale<=100)||!isFinite(a))throw Error('检查缩放比例和旋转角度')
 const buffer=new ArrayBuffer(84+50*mesh.length/9),v=new DataView(buffer)
 v.setUint32(80,mesh.length/9,true)
 let lo=[Infinity,Infinity,Infinity],hi=lo.map(n=>-n)
 for(let i=0;i<mesh.length;i+=9){
  let p=[],start=84+i/9*50
  for(let k=0;k<9;k+=3){
   const [x,y,z]=[mesh[i+k],mesh[i+k+1],mesh[i+k+2]]
   const t=[x*Math.cos(a)-y*Math.sin(a),x*Math.sin(a)+y*Math.cos(a),z].map(x=>x*scale)
   t.forEach((n,j)=>{lo[j]=Math.min(lo[j],n);hi[j]=Math.max(hi[j],n);v.setFloat32(start+12+(k+j)*4,n,true)})
   p.push(t)
  }
  const [u,w]=[p[1],p[2]].map(r=>r.map((x,j)=>x-p[0][j]))
  const normal=[0,1,2].map(j=>u[(j+1)%3]*w[(j+2)%3]-w[(j+1)%3]*u[(j+2)%3])
  let len=Math.hypot(...normal)
  if(!len)throw Error('存在退化三角面，请先修复')
  normal.forEach((n,j)=>v.setFloat32(start+4*j,n/len,true))
 }
 dimensions=hi.map((m,j)=>+(m-lo[j]).toFixed(4)).join(' × ')+' mm'
 stl=new Blob([buffer],{type:'model/stl'})
 $('bounds').textContent=dimensions+' · '+mesh.length/9+' 面 · '+integrity
 $('stlSave').disabled=false

 try{
  if(!viewer)viewer=createViewer($('localViewer'))
  await viewer.show(buffer)
  $('meshTip').hidden=true
 }catch{$('meshTip').textContent='此环境未启用 WebGL，仍可查看尺寸和导出'}
}
function fail(e){$('bounds').textContent=e.message||'请检查模型';$('stlSave').disabled=true;dimensions=''}
async function openFile(f){
 if(!f)return
 mesh=null;stl=null
 if(f.size>50000000)throw Error('请先将模型精简至 50 MB 以下')
 fileName=f.name.replace(/\.[^.]+$/,'')
 let raw=await f.arrayBuffer(),p
 if(/\.obj$/i.test(f.name))p=pointsFromOBJ(new TextDecoder().decode(raw))
 else if(/\.3mf$/i.test(f.name))p=pointsFrom3MF(raw)
 else if(/\.stl$/i.test(f.name)){
  let g=new STLLoader().parse(raw);p=g.attributes.position.array;g.dispose()
 }else throw Error('仅支持 STL、OBJ 和 3MF')
 integrity=audit(p);mesh=p;$('zoomMesh').value=100;$('rotMesh').value=0;await redraw()
}
$('meshFile').onchange=e=>openFile(e.target.files[0]).catch(fail)
document.ondragover=e=>e.preventDefault()
document.ondrop=e=>{e.preventDefault();openFile(e.dataTransfer.files[0]).catch(fail)}
$('localReset').onclick=()=>viewer?.reset()
for(let id of ['zoomMesh','rotMesh'])$(id).onchange=()=>redraw().catch(fail)
$('stlSave').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(stl);a.download=fileName+'-副本.stl';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),10000)}
$('makePrompt').onclick=()=>{
 const brief=$('brief').value.trim()
 if(!brief){$('brief').focus();$('promptStatus').textContent='请先写下物品用途或尺寸。';return}
 const material=brief.match(/\b(PLA|PETG|ABS|TPU|ASA)\b/i)?.[1]||'待确认'
 const dims=brief.match(/[0-9.]+\s*(?:[×x*]\s*[0-9.]+\s*){0,2}(?:mm|cm|毫米|厘米)/gi)
 $('generated').value=['请为日常用品或实验室辅助件生成可编辑的参数化 3D 模型。','用途与外形：'+brief,'需求尺寸：'+(dims?.join('、')||'待确认'),dimensions?'当前预览包围盒：'+dimensions:'尺寸单位：mm','材料：'+material,'请列明待确认的接口、装配间隙和承载条件，不要猜测缺失尺寸。','输出可调参数表与模型文件，检查封闭性、法向和干涉，说明建议摆放方向。仅生成设计，供人工复核。'].join('\n')
 $('generated').hidden=false;$('copyPrompt').disabled=false;$('promptStatus').textContent='已在本机生成，复制前可直接修改。'
}
$('copyPrompt').onclick=async()=>{try{await navigator.clipboard.writeText($('generated').value);$('promptStatus').textContent='已复制'}catch{$('generated').select();$('promptStatus').textContent='请按 Ctrl+C'}}
