import {mount} from './columns.js'
import {attachKnowledge,citationLocation} from './knowledge.js'
import {createVerifier} from './evidence.js'
import {createCrystal} from './crystal.js'
const $=id=>document.getElementById(id), val=id=>$(id).value.trim()
const show=(id,visible)=>$(id).hidden=!visible
const text=(id,s)=>$(id).textContent=s
function node(tag,content,cls=''){
  const n=document.createElement(tag);n.textContent=content;n.className=cls;return n
}
const keyRx=/^[a-zA-Z][\w-]{0,39}$/
function num(id){
  if(!val(id)||!Number.isFinite(+val(id)))throw Error('请补齐数字参数')
  return +val(id)
}
function numbers(str){return str.split(/[\s,，]+/).map(x=>{
  if(!x||!Number.isFinite(+x))throw Error('数值格式有误');return +x
})}
let book={library:[],version:1,abstract:'',keywords:'',contents:false,title:'研究报告',author:'',items:[],figures:[],chapters:[{title:'研究结果',text:''}],bibliography:''}
let dirty=false,current=null,preview=null,blobInput=null,example=false,busy=false
function status(s,cls=''){text('status',s);$('status').className=cls}
let pendingSave='',draftData=false,draftFigure=false,selectedKind=val('kind')
function warn(){
  const notes=[]
  if(draftData)notes.push('分析输入未加入项目，请先点“计算并加入项目”。')
  if(draftFigure)notes.push('图稿未加入项目，请先点“预览并加入论文”。')
  if(pendingSave)notes.push('已请求下载，请选取刚下载的 JSON 核对。')
  text('pending',notes.join(' '));show('care',notes.length>0);show('confirmLabel',!!pendingSave)
}
function risk(){return dirty||!!pendingSave||draftData||draftFigure}
function discard(){return !draftData||confirm('当前分析输入还没有加入项目。放弃输入吗？')}
$('analysis').addEventListener('input',e=>{
  if(e.target.id!=='kind'&&!e.target.closest('#columns18')&&e.target.matches('input,textarea,select')){
    draftData=true;warn()
  }
})
$('fig').addEventListener('input',()=>{draftFigure=true;warn()})
function edit(){pendingSave='';warn();resetVerification();dirty=true;text('state','有未保存的修改');text('reading','');text('issues','已修改，请重新检查。')}
window.addEventListener('beforeunload',e=>{if(risk()){e.preventDefault();e.returnValue=''}})
function task(fn){return async()=>{
  if(busy)return
  busy=true
  status('正在本机处理…','busy')
  document.querySelectorAll('section,header,nav,#tracePanel').forEach(n=>n.inert=true)
  try{await fn()}catch(e){status(e.message,'error');$('status').scrollIntoView({block:'nearest'})}
  finally{busy=false;document.querySelectorAll('section,header,nav,#tracePanel').forEach(n=>n.inert=false)}
}}
function button(title,fn){
  let b=node('button',title);b.onclick=fn;return b
}
async function call(url,obj,asFile=false){
  let r=await fetch('/api/research/'+url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(obj)})
  if(!r.ok){let a=await r.json().catch(()=>({}));throw Error(a.detail||'处理失败 '+r.status)}
  return asFile?r.blob():r.json()
}
function save(name,obj){
  let a=document.createElement('a')
  a.href=URL.createObjectURL(obj instanceof Blob?obj:new Blob([JSON.stringify(obj,null,2)],{type:'application/json'}))
  a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000)
}
function tab(k){
  for(const n of document.querySelectorAll('nav button')){
    const on=k===n.dataset.tab;show(n.dataset.tab,on);n.classList.toggle('on',on)
  }
}
for(const n of document.querySelectorAll('nav button'))n.onclick=()=>tab(n.dataset.tab)
const magnetic=['T','mT','Oe','kOe'],kinds=['Raman','XPS','FMR-D']
const lab=createCrystal({items:()=>book.items,sha,status,copy:replay,save,task})
function options(){
  selectedKind=val('kind')
  const k=val('kind'),life=k==='Weibull',cr=k==='Crystal',studio=k==='Studio'
  show('therm',life);show('unitBox',life||k.startsWith('FMR'));show('yBox',!(life||cr||studio))
  $('unit').replaceChildren(...(life?['h','s','day','cycle']:['mT','T','Oe','kOe']).map(x=>node('option',x)))
  show('auto',['XRD','FMR','NMR'].includes(k));show('diff',k==='XRD')
  show('fit',kinds.includes(k));show('etaLabel',k!=='FMR-D');show('template',!studio)
  text('tip',cr?'JSON 晶胞顺序 a b c α β γ，单位 Å、度。原子为分数坐标，刚度矩阵为 6×6 GPa，支持编辑下方示例。':
    life?'UTF-8 两列 time,event。1 为失效，0 为右删失。':studio?'从可视化工作台导出窗口转入整版图，保留当前绘图数据及其来源标识。':
    '两列文本，横轴为 '+({XPS:'结合能 eV',Raman:'拉曼位移 cm⁻¹',NMR:'化学位移 ppm',XRD:'2θ 度'}[k]||'所选磁场单位')+'。')
  lab.visible()
}
function next(list,prefix){let i=1;while(list.some(t=>t.key===prefix+i))i++;return prefix+i}
function reset(){
  draftData=false;warn()
  lab.load()
  for(const id of ['file','paste','sample','experiment','hkl','centers'])$(id).value=''
  $('stress').checked=false;blobInput=null;example=false;text('fileInfo','');$('key').value=next(book.items,'s')
}
$('kind').onchange=()=>{if(!discard()){$('kind').value=selectedKind;return}reset();options()}
$('reset').onclick=()=>{if(!discard())return;reset();status('已清空分析输入，项目数据仍保留。')}
$('file').onchange=()=>{
  blobInput=$('file').files[0];$('paste').value='';example=false;text('fileInfo',blobInput?.name||'')
}
$('paste').oninput=()=>{blobInput=null;$('file').value='';text('fileInfo','')}
$('template').onclick=()=>{
  if(!discard())return
  reset();example=true;draftData=true;warn()
  let k=val('kind'),rows=[]
  if(k==='Crystal'){
    const cell=a=>({cell:[a,a,a,90,90,90],plane:[0,0,1],u:[1,0,0],v:[0,1,0],repeat:1,positions:[[0,0,0]],species:[1]})
    const demo={film:cell(4.04),substrate:cell(4),symprec_A:1e-5,search_limit:10}
    lab.load(demo)
    $('paste').value=JSON.stringify(demo,null,2)
  }else if(k==='Weibull')$('paste').value='time,event\n8,1\n15,1\n20,1\n24,0\n30,1\n38,0'
  else{
    let center={XRD:28.44,NMR:4,Raman:520,XPS:285,FMR:300,'FMR-D':300}[k]
    let w={XRD:.18,NMR:.05}[k]||2
    for(let i=-160;i<=160;i++){
      const t=i/15
      rows.push([center+t*w,k==='FMR-D'?-8*t/(1+4*t*t)**2:.2+.5/(1+4*t*t)+.5*Math.exp(-4*Math.log(2)*t*t)].join(','))
    }
    $('paste').value=rows.join('\n')
    $('width').value=w;$('centers').value=center
    if(k==='XRD')$('hkl').value='28.44 1 1 1'
  }
  $('sample').value='示例-'+k;$('experiment').value='合成格式示例，仅用于演示'
  status('当前为合成示例，不代表实际测量。')
}
async function sha(bytes){
  return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('')
}
async function input(){
  let dataFile=blobInput
  if(lab.editing()){
    const obj=await lab.collect()
    dataFile=new File([JSON.stringify(obj)],example?'example-crystal.json':'interface.json')
  }
  if(dataFile?.size>16*1024*1024)throw Error('单份数据不能超过 16 MiB')
  const bytes=dataFile?new Uint8Array(await dataFile.arrayBuffer()):new TextEncoder().encode($('paste').value)
  if(!bytes.length)throw Error('请选择文件或粘贴数据')
  if(bytes.length>16*1024*1024)throw Error('单份数据不能超过 16 MiB')
  let s=''
  for(let i=0;i<bytes.length;i+=16384)s+=String.fromCharCode(...bytes.subarray(i,i+16384))
  let kind=val('kind'),src={filename:dataFile?.name||((example?'example-':'clipboard-')+kind+(['Crystal','Studio'].includes(kind)?'.json':'.csv')),
    kind,raw:btoa(s),sha256:await sha(bytes),sample:val('sample'),experiment:val('experiment')}
  if(!src.sample||!src.experiment)throw Error('请填写样品编号与实验参数')
  if(kind.startsWith('FMR')||kind==='Weibull')src.unit=val('unit')
  if(!$('yBox').hidden)src.y_unit=val('yunit')
  if(kinds.includes(kind)){
    src.centers=numbers(val('centers'));src.width=num('width')
    if(kind!=='FMR-D')src.eta=num('eta')
  }
  if(!$('auto').hidden)src.prominence=num('prominence')
  if(kind==='XRD'){
    src.wavelength=num('wave')
    src.indices=val('hkl')?val('hkl').split(/\n/).filter(x=>x.trim()).map(x=>{
      let [position,...hkl]=numbers(x.trim());return {position,hkl}
    }):[]
  }
  if(kind==='Weibull'&&$('stress').checked)src.stress={test_C:num('testC'),use_C:num('useC'),energy_eV:num('ev')}
  return src
}
const figurePayload=(f,items=book.items)=>({figure:f,items:items.filter(x=>f.keys.includes(x.key))})
function invalidate(){
  show('plateSize',false);show('plateWarnings',false);preview=null;show('plate',false);show('downloads',false);text('figHint','选择或添加图件，以重新生成预览。')
}
async function inspect(item){
  const r=await call('figure?vector=1',figurePayload({key:'single',caption:'preview',keys:[item.key]},[item]))
  $('proof').src='data:image/svg+xml;base64,'+r.proof;show('proof',true);show('blank',false)
  current=r.records[item.key];text('result',JSON.stringify(current,null,2));show('raw',true);$('record').disabled=false
  const o=current.results,stats=$('stats');stats.replaceChildren()
  const add=(label,v)=>{if(v==null)return;const d=node('div',label);d.append(node('b',typeof v==='number'?+v.toPrecision(7):v));stats.append(d)}
  add('样品',current.sample_id);add('单位',current.units)
  if(o.peaks)for(const [i,p] of o.peaks.entries()){
    add('峰 '+(i+1)+' · 中心',p.center);add('FWHM',p.fwhm);add('峰峰宽',p.peak_to_peak);add('面间距 Å',p.d);add('晶格 Å',p.a)
  }
  for(let [k,label] of Object.entries({r2:'R²',rmse:'RMSE',fx_pct:'x 失配 %',fy_pct:'y 失配 %',delta_angle_deg:'夹角差 °',young_normal_GPa:'法向 E / GPa',shape:'形状 β',scale:'尺度 η',B10:'B10',use_B10:'使用条件 B10',acceleration:'加速因子',right_censored:'右删失数'}))add(label,o[k])
  add('薄膜空间群',o.film?.symmetry?.international);add('衬底空间群',o.substrate?.symmetry?.international)
  if(o.residual){
    add('拟合点 / 总点数',o.residual.n+' / '+o.residual.total)
    add('残差 RMSE · '+o.residual.unit,o.residual.rmse)
    add('最大绝对残差 · '+o.residual.unit,o.residual.max_abs)
  }
  lab.result(current,item,add)
  text('notes',current.constraints+' '+current.notes.join(' ')+' '+(current.uncertainty?.method||current.uncertainty))
  status(item.key+' 已核对原始数据并完成计算。')
}
$('run').onclick=task(async()=>{
  let key=val('key')
  if(!keyRx.test(key)||book.items.some(x=>x.key===key))throw Error('数据键须唯一，以英文字母开头，限 40 位字母、数字、横线或下划线')
  let item={key,source:await input()}
  if(totalSize(book)+item.source.raw.length>52500000)throw Error('项目过大，请拆分项目')
  await inspect(item)
  book.items.push(item);draftData=false;edit();renderLists();$('key').value=next(book.items,'s')
})
$('record').onclick=()=>save('record.json',current)
function replay(item){
  if(!discard())return
  reset();draftData=true;warn()
  let s=item.source
  $('kind').value=s.kind;options()
  $('sample').value=s.sample;$('experiment').value=s.experiment
  $('centers').value=(s.centers||[]).join(' ')
  $('hkl').value=(s.indices||[]).map(a=>[a.position,...a.hkl].join(' ')).join('\n')
  $('yunit').value=s.y_unit||'a.u.';$('prominence').value=s.prominence??5
  $('wave').value=s.wavelength??1.5406;$('eta').value=s.eta??.5;$('width').value=s.width??1
  if(s.unit)$('unit').value=s.unit
  if(s.stress){
    $('stress').checked=true;$('testC').value=s.stress.test_C
    $('useC').value=s.stress.use_C;$('ev').value=s.stress.energy_eV
  }
  const data=Uint8Array.from(atob(s.raw),c=>c.charCodeAt(0))
  blobInput=new File([data],s.filename)
  if(s.kind==='Crystal'){
    $('paste').value=new TextDecoder().decode(data)
    lab.load(JSON.parse($('paste').value))
  }
  text('fileInfo',s.filename+' · '+s.sha256.slice(0,12))
  status('已复制 '+item.key+' 的输入。调整后计算将新增记录。')
}
let restored=false
const resetVerification=createVerifier({
  project:()=>book.items.length||book.figures.length||dirty||restored?book:null,
  sha,status,save,call,node,task
})

function renderLists(){
  lab.refresh()
  const entries=$('items'),pick=$('pick'),plates=$('plates')
  for(const n of [entries,pick,plates])n.replaceChildren()
  text('count',book.items.length)
  for(const item of book.items){
    let line=node('div','','row line')
    line.append(node('b',item.key),node('span',item.source.sample+' · '+item.source.kind),button('查看',task(()=>inspect(item))),button('复制参数',()=>replay(item)),button('移出',()=>{
      if(book.figures.some(f=>f.keys.includes(item.key)))return status('请先移出使用该数据的图件。','error')
      if(!confirm('从当前项目移出 '+item.key+'？原文件不受影响。'))return
      book.items=book.items.filter(x=>x!==item);edit();clearProof();renderLists();invalidate()
    }))
    entries.append(line);pick.append(button('+ '+item.key,()=>{$('keys').value=(val('keys')+' '+item.key).trim();syncRows()}))
  }
  for(const [i,f] of book.figures.entries()){
    let line=node('div','','row line')
    line.append(node('b','图 '+(i+1)+' · '+f.key),node('span',f.keys.join(' / ')),button('查看与调整',task(async()=>{
      if(draftFigure&&!confirm('放弃尚未加入项目的图稿，载入这张图吗？'))return
      draftFigure=false;warn()
      for(let [id,v] of Object.entries({fkey:f.key,keys:f.keys.join(' '),caption:f.caption,dpi:f.dpi,size:f.width,palette:f.palette}))$(id).value=v
      loadPlate(f);await display(f)
    })),button('↑',()=>move(book.figures,i,-1)),button('↓',()=>move(book.figures,i,1)),button('移出',()=>{
      if(!confirm('移出图 '+f.key+'？'))return
      book.figures.splice(i,1);edit();invalidate();renderLists()
    }))
    plates.append(line)
  }
  tags()
}
function move(rows,i,offset){
  if(!rows[i+offset])return
  ;[rows[i],rows[i+offset]]=[rows[i+offset],rows[i]]
  edit();renderLists();chapters()
}
function clearProof(){
  $('crystalResult').replaceChildren()
  current=null;show('raw',false);show('blank',true);show('proof',false)
  $('record').disabled=true;for(const id of ['stats','result','notes'])text(id,'')
}
let panelRows=[]
function drawRows(){
  const box=$('panelRows')
  box.replaceChildren()
  for(const [i,item] of panelRows.entries()){
    const row=node('div','','panelEdit'), title=node('input','')
    title.value=item.title;title.placeholder='标题（可选）';title.maxLength=70
    title.setAttribute('aria-label','面板 '+(i+1)+' 标题')
    title.oninput=()=>{item.title=title.value;invalidate()}
    const change=offset=>{
      if(!offset)panelRows.splice(i,1)
      else [panelRows[i],panelRows[i+offset]]=[panelRows[i+offset],panelRows[i]]
      $('keys').value=panelRows.map(t=>t.key).join(' ')
      drawRows();invalidate()
    }
    row.append(node('b',String.fromCharCode(97+i)+' · '+item.key),title)
    for(const [symbol,label,step] of [['↑','上移',-1],['↓','下移',1],['×','移出',0]]){
      const btn=button(symbol,()=>change(step))
      btn.disabled=step!==0&&!panelRows[i+step]
      btn.setAttribute('aria-label',label+'面板 '+(i+1))
      row.append(btn)
    }
    box.append(row)
  }
}
const panelKeys=()=>val('keys').split(/[\s,，]+/).filter(Boolean)
function syncRows(){
  const prior=panelRows.slice()
  panelRows=panelKeys().slice(0,6).map(key=>{
    const i=prior.findIndex(x=>x.key===key)
    return i===-1?{key,title:''}:prior.splice(i,1)[0]
  })
  drawRows();invalidate()
}
function loadPlate(f){
  $('gridCols').value=f.columns||0;$('plateHeight').value=f.height??''
  $('altText').value=f.alt||''
  $('residuals').checked=!!f.residuals
  $('sharedAxes').value=f.shared||'none';$('editSvg').checked=!!f.editable
  panelRows=f.keys.map((key,i)=>({key,title:f.titles?.[i]||''}));drawRows()
}
function figureSettings(){
  const keys=panelKeys()
  if(!keys.length||keys.length>6)throw Error('请选择 1 至 6 个面板')
  if(!val('caption'))throw Error('请填写图注')
  const titles=panelRows.map(t=>t.title.trim())
  return {key:val('fkey'),keys,caption:val('caption'),dpi:num('dpi'),width:num('size'),palette:val('palette'),
    columns:num('gridCols'),height:val('plateHeight')?num('plateHeight'):null,shared:val('sharedAxes'),
    editable:$('editSvg').checked,residuals:$('residuals').checked,alt:val('altText'),titles:titles.some(Boolean)?titles:[]}
}
$('keys').oninput=syncRows
for(const id of ['caption','fkey','dpi','size','palette','gridCols','plateHeight','sharedAxes','editSvg','residuals','altText'])$(id).oninput=invalidate
$('tryPlate').onclick=task(async()=>{await display(figureSettings());status('预览已生成，尚未写入论文。')})
async function display(f){
  invalidate()
  const r=await call('figure?vector=1',figurePayload(f))
  const l=r.layout
  text('plateSize',l.width+' × '+l.height+' mm　·　'+l.dpi+' dpi　·　'+l.columns+' 列'+(l.arrangement==='lead'?'　·　首图跨栏':''))
  show('plateSize',true);text('plateWarnings',l.warnings.join('。'));show('plateWarnings',l.warnings.length>0)
  show('points',!!f.residuals)
  $('plate').alt=f.alt||f.caption
  preview=f;$('plate').src='data:image/svg+xml;base64,'+r.proof;show('plate',true);show('downloads',true);text('figHint',f.key+' · '+f.caption)
  status('已重算图件，下载将沿用这份预览。')
}
$('compose').onclick=task(async()=>{
  const f=figureSettings()
  let i=book.figures.findIndex(x=>x.key===f.key)
  if(i>=0&&!confirm('替换当前项目中的 '+f.key+'？'))return status('保留原图。')
  await display(f)
  if(i>=0)book.figures[i]=f;else book.figures.push(f)
  draftFigure=false
  edit();renderLists();$('fkey').value=next(book.figures,'f');$('keys').value='';$('caption').value='';loadPlate({keys:[]})
})
for(const b of $('downloads').children)if(b.tagName==='BUTTON')b.onclick=task(async()=>{
  if(!preview)throw Error('请先生成预览')
  let fmt=b.textContent.toLowerCase()
  save(preview.key+'.'+fmt,await call('figure?fmt='+fmt,figurePayload(preview),true))
  status('已生成 '+preview.key+'.'+fmt)
})

let active=0
function tags(){
  $('tags').replaceChildren()
  const refs=book.bibliography.split(/\n/).map(s=>s.trim().split(/\s+/)[0]).filter(s=>keyRx.test(s))
  for(const t of [...book.figures.map(f=>'fig:'+f.key),...book.items.map(i=>'tab:'+i.key),...book.chapters.filter(c=>keyRx.test(c.key||'')).map(c=>'sec:'+c.key),...refs.map(k=>'@'+k)]){
    $('tags').append(button('['+t+']',()=>{
      let a=$('chapters').querySelectorAll('textarea')[active]||$('chapters').querySelector('textarea')
      a.setRangeText('['+t+']',a.selectionStart,a.selectionEnd,'end');a.oninput();a.focus()
    }))
  }
}
function chapters(){
  tags()
  $('chapters').replaceChildren()
  const target=$('citeChapter'),prev=target.value
  target.replaceChildren(...book.chapters.map((c,i)=>new Option('第 '+(i+1)+' 章 · '+c.title,String(i))))
  if(prev&&book.chapters[Number(prev)])target.value=prev
  for(let [i,c] of book.chapters.entries()){
    const part=node('div','','line'),row=node('div','','row')
    let title=node('input',''),body=node('textarea','')
    title.value=c.title;body.rows=6;body.value=c.text;title.setAttribute('aria-label','章标题');body.setAttribute('aria-label','正文')
    title.oninput=()=>{c.title=title.value;target.options[i].text='第 '+(i+1)+' 章 · '+c.title;edit()};body.oninput=()=>{c.text=body.value;edit()}
    body.onfocus=()=>active=i
    row.append(node('b','第 '+(i+1)+' 章'),button('↑',()=>move(book.chapters,i,-1)),button('↓',()=>move(book.chapters,i,1)),button('移出',()=>{
      if(book.chapters.length===1||!confirm('从当前稿件中移出这一章？'))return
      book.chapters.splice(i,1);edit();chapters()
    }))
    const key=node('input','')
    key.setAttribute('aria-label','章节键');key.placeholder='章节键（可选）';key.maxLength=40
    key.value=c.key||'';key.oninput=()=>{c.key=key.value.trim()||null;edit();tags()}
    part.append(row,title,key,body);$('chapters').append(part)
  }
}
$('newChapter').onclick=()=>{book.chapters.push({title:'新章节',text:''});edit();chapters();$('chapters').querySelector('div.line:last-child textarea').focus()}
for(let k of ['title','author','abstract','keywords','bibliography'])$(k).oninput=()=>{book[k]=$(k).value;edit();if(k==='bibliography')tags()}
$('contents').onchange=()=>{book.contents=$('contents').checked;edit()}
$('csl').onchange=task(async()=>{
  const f=$('csl').files[0];$('csl').value=''
  const box=$('refPreview')
  box.replaceChildren();box.hidden=true
  if(!f)return status('已取消导入。')
  if(f.size>4000000)throw Error('请分批导入，文件上限为 4 MB')
  const prior=book.bibliography, currentBook=book
  const data=await call('references',{text:new TextDecoder('utf-8',{fatal:true}).decode(await f.arrayBuffer()),bibliography:prior})
  box.hidden=false
  const summary='可添加 '+data.added.length+' 条，跳过 '+data.skipped.length+' 条。'
  box.append(node('b',summary))
  const rows=node('div','','refRows')
  for(const x of [...data.added,...data.skipped,...data.warnings])rows.append(node('p',x))
  box.append(rows)
  if(data.added.length)box.append(button('添加到书目',()=>{
    if(prior!==book.bibliography||book!==currentBook)return status('书目已修改，请重新导入预览。','error')
    $('bibliography').value=[prior,...data.added].filter(Boolean).join('\n')
    $('bibliography').oninput();box.replaceChildren();box.hidden=true
    status('已加入 '+data.added.length+' 条。请核对条目并保存项目。')
  }))
  box.append(button('取消',()=>{box.replaceChildren();box.hidden=true;status('书目未变。')}))
  status(summary+' 确认后才写入项目。')
})
async function check(){
  let r=await call('book',book)
  text('issues','');$('issues').className=r.errors.length?'error':''
  for(let msg of [...r.errors,...r.warnings])$('issues').append(node('div',msg))
  if(!r.errors.length)$('issues').prepend(node('b','未发现未定义或重复的引用键。'))
  $('reading').replaceChildren(node('h2',book.title),node('p',book.author))
  if(r.abstract)$('reading').append(node('h3','摘要'),node('p',r.abstract))
  if(book.keywords)$('reading').append(node('p','关键词　'+book.keywords))
  if(book.contents)$('reading').append(node('h3','目录'),node('p',r.chapters.map(c=>c[0]).join('\n')))
  for(const [title,t] of r.chapters)$('reading').append(node('h3',title),node('p',t))
  r.captions.forEach((c,i)=>$('reading').append(node('p','图 '+(i+1)+'　'+c)))
  for(const ref of r.references)$('reading').append(node('p',ref))
  status(r.errors.length?'请修改引用问题后再导出。':'检查完成。',r.errors.length?'error':'')
  return !r.errors.length
}
$('check').onclick=task(check)
for(const b of $('exports').children)b.onclick=task(async()=>{
  if(!await check())return
  status('重新计算数据并编排图表…','busy')
  const fmt=b.dataset.fmt
  save('thesis.'+fmt,await call('book?fmt='+fmt,book,true));status('已生成论文文件。')
})
function totalSize(obj){return new Blob([JSON.stringify(obj)]).size}
$('save').onclick=task(async()=>{
  if(totalSize(book)>58000000)throw Error('文件超限，请拆分项目')
  if((draftData||draftFigure)&&!confirm('未加入项目的分析输入或图稿不会写入文件。仅保存已加入的内容吗？'))return status('请先加入未保存的内容。')
  await call('book?fmt=restore',book)
  const bytes=new TextEncoder().encode(JSON.stringify(book,null,2))
  if(bytes.length>58000000)throw Error('项目超过可重开的 58 MB 限制，请分开保存。')
  const target=await sha(bytes)
  save('PeakLab-'+new Date().toISOString().replace(/[:.]/g,'-')+'.json',book)
  pendingSave=target;warn();text('state','等待文件核对');status('请核对下载目录中的项目 JSON。项目含原始数据，不宜直接分享。')
})
$('confirmSave').onchange=task(async()=>{
  const input=$('confirmSave'),file=input.files[0];input.value=''
  if(!file||!pendingSave)return
  if(file.size>58000000||await sha(await file.arrayBuffer())!==pendingSave)
    throw Error('文件与本次下载不一致。当前项目未替换，请重新选择或重新保存。')
  if(await sha(new TextEncoder().encode(JSON.stringify(book,null,2)))!==pendingSave)
    throw Error('项目已修改，请重新保存。')
  restored=true;dirty=false;pendingSave='';warn();text('state','已核对保存文件')
  status('项目文件与本次保存逐字节一致。未加入的输入仍需另行处理。')
})
$('open').onchange=task(async()=>{
  let file=$('open').files[0];$('open').value=''
  if(!file||risk()&&!confirm('打开保存的项目将替换当前未保存内容，继续？'))return status('已取消打开。')
  if(file.size>58000000)throw Error('项目文件超过 58 MB')
  const nextBook=JSON.parse(await file.text())
  const checked=await call('book?fmt=restore',nextBook)
  for(const {source:s} of checked.items){
    if(await sha(Uint8Array.from(atob(s.raw),c=>c.charCodeAt(0)))!==s.sha256)throw Error('数据摘要不一致，保留当前项目')
  }
  resetVerification();$('refPreview').replaceChildren();$('refPreview').hidden=true;restored=true;book=checked;$('contents').checked=!!book.contents;library();dirty=false;draftFigure=false;pendingSave='';active=0
  for(const id of ['title','author','abstract','keywords','bibliography'])$(id).value=book[id]
  text('state','已载入');text('reading','');text('issues','请重新检查引用。')
  $('fkey').value=next(book.figures,'f');$('keys').value='';$('caption').value='';loadPlate({keys:[]})
  clearProof();invalidate();reset();renderLists();chapters();tab('analysis')
  status('已恢复并比对 '+book.items.length+' 份原始数据的摘要。查看或导出时重新计算。')
})
options();renderLists();chapters();invalidate()
if(window.opener&&location.hash==='#transfer'){
  const parent=window.opener
  const receive=e=>{
    if(e.origin!==location.origin||e.source!==parent||e.data?.type!=='peaklab-plate')return
    window.removeEventListener('message',receive)
    if(!discard())return
    $('kind').value='Studio';options();reset();draftData=true;warn()
    blobInput=new File([JSON.stringify(e.data.payload)],'Figure-Studio.json')
    text('fileInfo','已接收 '+e.data.payload.plate.panels.length+' 幅工作台图形')
    status('已接收当前工作台的组图快照。填写样品及实验信息后加入项目。')
    window.opener=null
  }
  window.addEventListener('message',receive)
  parent.postMessage('peaklab-ready',location.origin)
}

const clearProposal=attachKnowledge({$,node,button,status,task,call,save,getBook:()=>book,library,edit,totalSize})
function library(){
  clearProposal()
  text('docs','');text('hits','');$('report').disabled=true
  for(const d of book.library){
    let row=node('div','','line row')
    row.append(node('b',d.filename),node('small',d.sha256.slice(0,12)),button('移出',()=>{
      if(confirm('从项目移除此文献的提取正文？')){book.library=book.library.filter(x=>x!==d);library();edit()}
    }))
    $('docs').append(row)
  }
}
$('doc').onchange=task(async()=>{
  let f=$('doc').files[0];$('doc').value=''
  if(!f)return status('已取消。')
  if(f.size>16*1024*1024||book.library.length>=40)throw Error('每份不超过 16 MiB，每项目最多 40 份')
  const r=await fetch('/api/research/import?name='+encodeURIComponent(f.name),{method:'POST',headers:{'Content-Type':'application/octet-stream'},body:f})
  const d=await r.json()
  if(!r.ok)throw Error(d.detail)
  if(book.library.some(x=>x.sha256===d.sha256))throw Error('该文献已导入')
  const all=[...book.library,d]
  if(all.reduce((n,x)=>n+x.pages.join('').length,0)>1500000||totalSize(book)+totalSize(d)>52500000)throw Error('此项目容量不足，请拆分资料')
  book.library=all;library();edit();status('已提取正文，可检索或留空查看摘要。')
})
$('find').onclick=task(async()=>{
  if(!book.library.length)throw Error('请添加资料')
  const data=await call('search',{library:book.library,query:val('query')})
  text('hits',data.method+' · '+data.segments+' 段')
  for(const h of data.hits){
    let a=node('div','','line')
    a.append(node('b',h.filename+' · '+citationLocation(h)),node('p',h.excerpt))
    a.append(button('插入选中章末',()=>{
      const target=$('chapters').querySelectorAll('textarea')[Number($('citeChapter').value)]
      if(!target)throw Error('请先选择章节')
      const quote=('“'+h.excerpt+'” （'+h.filename+' · '+citationLocation(h)+' · SHA-256 '+h.sha256+'）')
        .replace(/\[(?=@|fig:|tab:|sec:)/g,'［').replace(/[\x00-\x1f]/g,' ')
      if(target.value.length+quote.length+2>200000)return status('章节已满，请拆分。','error')
      target.value+=(target.value?'\n\n':'')+quote;target.oninput()
      status('已在所选章节末尾插入摘录与来源。请核对引文并补齐书目。')
    }),button('加入参考文献草稿',()=>{
      let key='src'+h.sha256.slice(0,12)
      if(!book.bibliography.split('\n').some(t=>t.startsWith(key+' '))){
        $('bibliography').value=(book.bibliography+'\n'+key+' '+h.filename+' （待补齐作者、出处与年份）').trim()
        $('bibliography').oninput()
      }
      status('草稿键 [@'+key+']，请核对完整书目信息。')
    }),button('本机译文',task(async()=>{
      const r=await call('translate',{excerpt:h.excerpt})
      a.append(node('p',r.model+' · '+r.translation));status('机器翻译，需人工核对。')
    })))
    $('hits').append(a)
  }
  $('report').disabled=false;$('report').onclick=()=>save('excerpts.json',data)
  status('检索完成，共 '+data.hits.length+' 条。')
})

mount({$,task,save,status,sha})
if(location.hash==='#library'){tab('paper');$('exportKB').scrollIntoView({block:'center'})}
