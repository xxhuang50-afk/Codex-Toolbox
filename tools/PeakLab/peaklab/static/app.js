import {studio, importedFiles, studioPreset, studioStart} from './studio.js'
import {$,esc,icon,tool,options,select,input,num,check,fields,tell,fail,request,save,csv,close,modal,fmt,number} from './ui.js'
import {plot,spark} from './plot.js'

const modes={XRD:'XRD · X 射线衍射',XRR:'XRR · X 射线反射',RC:'Rocking Curve · 摇摆曲线',NMR:'NMR · 核磁共振',FMR:'FMR · 磁场扫描吸收谱',XY:'通用 XY 数据'}
const short={XRD:'XRD',XRR:'XRR',RC:'Rocking Curve',NMR:'NMR',FMR:'FMR',XY:'XY'}
const fitModels={'Pseudo-Voigt':'Pseudo-Voigt',Gaussian:'Gaussian',Lorentzian:'Lorentzian'}
const files=[]
const state={tab:'peaks',zoom:null,selected:-1,cursor:true,full:false}
let active,config,style,route,matrix,selection=[]
let batchSet=new Set(),batchSame=false,batchOverlay=false,format='svg'
let exportRows=[],previewUrl
const job=(f=active)=>({data:f.data,settings:f.settings})
const stem=()=>active.data.name.replace(/\.[^.]+$/,'')
const formButtons=label=>`<button class="outline" id="cancel">取消</button><button class="primary" id="apply">${label}</button>`
const selectFile=()=>select('dataset','数据文件',files.map(f=>f.data.name),files.indexOf(active))
const columnOptions=()=>active.data.columns.map((n,i)=>`${i+1} · ${n}`)
const empty=s=>`<div class="empty">${s}</div>`
const busy=empty('<i class="spinner"></i>正在计算')
const notice=s=>s?`<div class="notice">${icon('info',16)}${esc(s)}</div>`:''
const formats={svg:'SVG · 矢量图',pdf:'PDF · 矢量图',png:'PNG · 位图'}
const group=(list,n=2)=>`<div class="grid ${n===3?'three':''}">${list.join('')}</div>`
const diagramButtons=()=>`<div class="actions"><button class="outline" id="style" title="图形设置">${icon('sliders',16)}图形设置</button><button class="primary" id="export">${icon('download',16)}导出图形${icon('down',14)}</button></div>`
const guide=()=>modal('使用指南 · 公式与参考依据','<iframe title="使用指南" src="/static/guide.html"></iframe>','','wide guide')
const stored=()=>JSON.parse(localStorage.getItem('peaklab.settings.v1')||'{}')
function editForm(title,html,callback,button='应用',cls=''){
  modal(title,`<form id="edit" class="stack">${html}</form>`,formButtons(button),cls)
  $('cancel').onclick=close
  $('apply').onclick=()=>$('edit').requestSubmit()
  $('edit').onsubmit=async e=>{
    e.preventDefault()
    const btn=$('apply')
    btn.disabled=true
    try{await callback(fields(e.target));close()}catch(e){fail(e)}
    finally{btn.disabled=false}
  }
}
function makeFile(payload,sample=false){
  const f={...payload,sample,initial:structuredClone(payload.settings)}
  files.push(f)
  batchSet.add(f)
  return f
}
async function loadExample(name){
  const f=files.find(f=>f.sample&&f.data.name===name)
  return f||makeFile(await request('example?name='+encodeURIComponent(name)),true)
}
function renderFiles(){
  $('count').textContent=files.length
  $('filelist').innerHTML=files.length?files.map((f,i)=>`<div class="file ${f===active?'active':''}"><button data-file="${i}" title="${esc(f.data.name)}${f.sample?' · 模拟数据':''}">${f.image?'<img alt="" class="spark" src="data:image/png;base64,'+f.image+'">':spark(f)}
  <span><b>${esc(f.data.name)}</b><small>${f.image?'图片':short[f.settings.kind]} &nbsp;·&nbsp; ${number(f.data.rows.length)} 点</small></span></button>
  <button class="tool" aria-label="${esc(f.data.name)} 菜单" data-menu="${i}">${icon('more',17)}</button></div>`).join(''):empty('拖入文件或点击导入')
}
function choose(f){
  active=f
  matrix=null
  selection=f?f.data.columns.slice(0,12).map((_,i)=>i):[]
  Object.assign(state,{tab:'peaks',zoom:null,selected:-1,full:false})
  render()
  const row=document.querySelector('.file.active'),box=$('filelist')
  if(row){
    if(innerWidth<=760)box.scrollLeft=row.offsetLeft-box.offsetLeft-12
    else box.scrollTop=Math.max(0,row.offsetTop-box.offsetTop-box.clientHeight+row.offsetHeight)
  }
}
function fileMenu(index,btn){
  const f=files[index],menu=$('context')
  menu.innerHTML=`<button id="rename">${icon('edit',16)}重命名</button><button id="copy">${icon('copy',16)}创建副本</button>
  <button id="original">${icon('download',16)}保存数据 CSV</button><button id="remove" class="danger">${icon('trash',16)}从列表移除</button>`
  const bounds=btn.getBoundingClientRect()
  menu.hidden=false
  menu.style.left=Math.min(innerWidth-167,bounds.left)+'px'
  menu.style.top=Math.min(innerHeight-165,bounds.bottom)+'px'
  $('remove').onclick=()=>{
    batchSet.delete(f)
    files.splice(index,1)
    if(f===active)choose(files[0]);else render()
  }
  $('rename').onclick=()=>editForm('重命名文件',input('name','显示名称',f.data.name,'text','required maxlength="120"'),({name})=>{
    if(!name.trim())throw Error('请输入名称')
    f.data.name=name.trim()
    render()
  })
  $('copy').onclick=()=>{
    const dup=makeFile({data:{...f.data,name:'副本_'+f.data.name},settings:structuredClone(f.settings),image:f.image,notices:[...f.notices]},f.sample)
    choose(dup)
  }
  $('original').onclick=()=>csv(f.data.name.replace(/\.[^.]*$/,''),[f.data.columns,...f.data.rows])
}
function importModal(){
  modal('导入数据',`<div class="stack"><button id="choose">${icon('upload',24)}选择文件或拖放到此处
  <small>Excel / ODS / CSV / TXT / 图片 / PDF / Word<br>XY / XYE / XRDML / RAS / UXD / JDX / CIF / JSON<br>支持多选 · 单个文件上限 16 MiB</small></button>
  <h3>试用新版工作台</h3><div>
    <button data-demo="Materials_demo.xlsx" class="example">${icon('table',16)}材料性质与拉曼光谱<small>Excel · 两张表</small>${icon('plus',15)}</button>
    <button data-demo="Raman_trace.png" class="example">${icon('image',16)}从图片提取拉曼曲线<small>PNG</small>${icon('plus',15)}</button>
  </div>
  <h3>模拟示例数据</h3><div>${config.examples.map((n,i)=>`<button class="example" data-load="${i}">${icon('chart',16)}${esc(n)}<small>${['XRD','XRR','Rocking Curve','NMR','Pearson'][i]}</small>${icon('plus',15)}</button>`).join('')}</div></div>`)
  $('choose').onclick=()=>$('fileinput').click()
  document.querySelectorAll('[data-demo]').forEach(b=>b.onclick=async()=>{
    try{
      const result=await request('studio-example?name='+b.dataset.demo)
      const demo=result.files.map(d=>files.find(f=>f.sample&&f.data.name===d.data.name)||makeFile(d,true))
      close()
      importedFiles(demo)
      if(route!=='studio')location.hash='studio'
      choose(demo[0])
    }catch(e){fail(e)}
  })
  document.querySelectorAll('[data-load]').forEach(b=>b.onclick=async()=>{
    try{
      const f=await loadExample(config.examples[b.dataset.load])
      close();choose(f)
      if(+b.dataset.load===4)location.hash='matrix'
    }catch(e){fail(e)}
  })
}
async function upload(list){
  close()
  const imported=[],errors=[]
  tell('正在读取文件…')
  for(const file of list){
    try{
      if(file.size>16*1024*1024)throw Error('超过 16 MiB')
      const payload=await request('load?name='+encodeURIComponent(file.name),file)
      const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await file.arrayBuffer())),x=>x.toString(16).padStart(2,'0')).join('')
      payload.files.forEach(item=>imported.push(makeFile({...item,original:{name:file.name,sha256:hash}})))
      errors.push(...payload.warnings)
    }catch(e){errors.push(file.name+' · '+e.message)}
  }
  if(imported.length){
    batchSet=new Set([...batchSet].filter(f=>!f.sample))
    if(route==='studio'||imported[0].image||(route==='workspace'&&list.some(f=>/\.(xlsx?|xlsm|ods|pdf|docx|json|cif)$/i.test(f.name)))){
      importedFiles(imported)
      if(route!=='studio')location.hash='studio'
    }
    choose(imported[0])
    tell('已导入 '+imported.length+' 个文件，请核对类型与单位')
  }
  if(errors.length)modal('导入提示','<div class="stack">'+errors.map(notice).join('')+'</div>')
}
function slider(key,label,v,max,percent=false){
  return `<label class="slider"><div class="row">${label}<span class="${percent?'percent':''}"><input name="${key}" type="number" required value="${v}" min="${percent?.001:1}" step="${percent?'any':1}" max="${percent?100:200000}"></span></div>
  <input type="range" aria-label="${label}" min="${percent?.1:1}" max="${max}" step="${percent?.1:1}" value="${v}"></label>`
}
function parameters(){
  const s=active.settings
  $('controls').innerHTML=`<div class="section-title"><h2>${icon('sliders')}分析参数</h2>${tool('reset','reset','恢复初始参数')}</div>
  <form class="pad stack" id="params">${select('kind','分析类型',modes,s.kind)}
  ${select('model','拟合峰型',fitModels,s.model)}
  ${slider('prominence','最小突出度',s.prominence,25,true)}
  ${slider('distance','最小峰间距（点）',s.distance,100)}
  <button type="button" id="advanced">高级参数${icon('right',16)}</button>
  <button class="primary" id="run">${icon('play',16)}运行分析</button></form>`
  $('reset').onclick=()=>applySettings(structuredClone(active.initial)).catch(fail)
  $('params').querySelectorAll('.slider').forEach(el=>{
    const [n,r]=el.querySelectorAll('input')
    const sync=()=>{r.value=n.value;r.style.setProperty('--progress',100*(r.value-r.min)/(r.max-r.min)+'%')}
    r.oninput=()=>{n.value=r.value;sync()}
    n.oninput=sync
    sync()
  })
  $('params').oninput=()=>{$('run').innerHTML=icon('play',16)+'应用并运行'}
  $('params').onsubmit=e=>{e.preventDefault();applySettings(draft()).catch(fail)}
  $('advanced').onclick=()=>advanced(draft())
}
function draft(){
  if(!$('params'))return active.settings
  const orig=active.settings,s={...orig,...fields($('params'))}
  if(s.kind!==orig.kind)Object.assign(s,{indices:[],log_detect:s.kind==='XRR',y_unit:['XRD','RC'].includes(s.kind)?'counts':'a.u.'})
  if(s.kind==='FMR' && orig.kind!=='FMR')Object.assign(s,{model:'Lorentzian',x_unit:'mT'})
  return s
}
function advanced(s){
  const cols=columnOptions()
  const grid=[select('x','X 数据列',cols,s.x),select('y','Y 数据列',cols,s.y),
    num('low','分析起点（留空取最小值）',s.low),num('high','分析终点（留空取最大值）',s.high),
    num('window','拟合半窗 / 初始峰宽',s.window,'required min="1" max="15"'),
    num('smoothing','平滑点数（奇数，0 关闭）',s.smoothing,'required min="0" max="101"')]
  if(['XRD','XRR'].includes(s.kind))grid.push(num('wavelength','波长 λ (Å)',s.wavelength,'required min="0.000001"'))
  if(s.kind==='XRR')grid.push(select('xrr_axis','横轴物理量',{theta:'θ (°)', '2theta':'2θ (°)',q:'qz (Å⁻¹)'},s.xrr_axis))
  if(s.kind==='NMR')grid.push(num('frequency','谱仪频率 (MHz)',s.frequency,'required'))
  if(s.kind==='XRD')grid.push(num('reference','参考晶格常数 (Å)，可选',s.reference))
  if(s.kind==='FMR')grid.push(select('x_unit','磁场单位（不换算）',{mT:'mT',T:'T',Oe:'Oe',kOe:'kOe'},s.x_unit))
  if(s.kind==='XY')grid.push(input('x_unit','X 单位',s.x_unit,'text','required'))
  grid.push(input('y_unit','Y 单位',s.y_unit,'text','required'))
  editForm('高级参数 · '+short[s.kind],group(grid)+check('log_detect','使用 log₁₀(Y) 寻峰，仍以原始强度拟合',s.log_detect)+
    '<p>平滑仅用于识别候选峰。拟合半窗控制每个峰左右两侧的数据范围。晶面指数可在「晶格分析」中指定。</p>',f=>applySettings({...s,...f,x:+f.x,y:+f.y}),'应用并分析','medium')
}
async function applySettings(settings,appearance=style){
  const f=active,button=$('run')
  if(button)button.disabled=true
  try{
    const validated=await request('validate',{settings,style:appearance})
    const result=await request('analyze',{data:f.data,settings:validated.settings})
    Object.assign(f,{settings:validated.settings,result,error:null})
    if(f===active){
      style=validated.style
      Object.assign(state,{zoom:null,selected:-1})
      if(state.tab==='lattice'&&settings.kind!=='XRD')state.tab='peaks'
      render()
      tell('分析完成 · 成功拟合 '+result.peaks.length+' 个峰')
    }
  }finally{if(button)button.disabled=false}
}
async function workspace(){
  const f=active
  parameters()
  if(!f.result){
    $('content').innerHTML='<section class="card">'+busy+'</section>'
    try{f.result=await request('analyze',job(f))}
    catch(e){f.error=e.message;state.tab='data'}
    if(f!==active||route!=='workspace')return
  }
  workspaceView()
}
function workspaceView(){
  const r=active.result,s=active.settings
  const notes=[...active.notices,...(r?.notes||[]),active.error].filter(Boolean)
  const summary=r?.summary||{}
  let info=''
  if(summary.thickness)info='Kiessig 条纹估算膜厚 '+fmt(summary.thickness,2)+' nm · 请确认所选峰为连续同阶条纹，且远离临界角。'
  if(s.kind==='FMR')info='仅适用已校准的正向吸收峰，导数信号需先独立处理。请核对磁场单位 '+s.x_unit+'，切换单位不换算数值。'
  if(s.kind==='NMR')info='谱仪频率 '+s.frequency+' MHz · 以降序显示化学位移'
  $('content').innerHTML=notice(notes.join('。'))+(r?`<section id="figure" class="card ${state.full?'full':''}">
    <div class="charthead"><h2><span class="truncate" title="${esc(active.data.name)}">${esc(active.data.name)}</span><span class="badge">${short[s.kind]}</span>${active.sample?'<span class="sample-tag">模拟数据</span>':''}</h2>${diagramButtons()}</div>
    <div class="chartbar"><div class="legend"></div><div class="toolgroup">
    ${tool('cursor','target','十字光标')}${tool('in','zoomin','放大（也可在图上拖选）')}${tool('out','zoomout','缩小')}${tool('home','home','重置视图')}<i class="divider"></i>${tool('full',state.full?'reduce':'expand','切换全屏')}</div></div>
    <div id="chart"><svg id="plot" aria-label="交互式谱图"></svg><div id="tooltip" hidden></div></div></section>`:empty('请在高级参数中检查列选择或调整分析范围'))+
    (info?`<p class="hint">${icon('info',16)}${esc(info)}</p>`:'')+'<section class="card results" id="results"></section>'
  if(r && s.kind==='NMR'){
    const others=files.filter(f=>f!==active && f.settings.kind==='NMR')
    const panel=document.createElement('section')
    panel.className='card pad'
    panel.innerHTML=others.length ?
      select('referenceNMR','同核、同标定的参考谱',others.map(f=>f.data.name),0)+
      '<button type="button" class="outline">比较重叠 ppm 区间</button> <output></output>':
      '如需比较，请再导入一条谱线，并将两条曲线的分析类型都设为 NMR。'
    $('results').before(panel)
    if(others.length)panel.querySelector('button').onclick=async e=>{
      const button=e.currentTarget, output=panel.querySelector('output')
      button.disabled=true
      try{
        const other=others[panel.querySelector('select').selectedIndex]
        const m=await request('nmr-similarity',{left:job(),right:job(other)})
        output.textContent='余弦 '+fmt(m.cosine,5)+' · Pearson r '+fmt(m.pearson,5)+' · '+m.range.map(x=>fmt(x,4)).join(' – ')+' ppm · 各谱覆盖 '+m.coverage.map(x=>fmt(100*x,1)+'%').join(' / ')+'。未自动校准位移或校正基线。'
      }catch(err){output.textContent=err.message}
      finally{button.disabled=false}
    }
  }
  if(r){
    $('cursor').onclick=()=>{state.cursor=!state.cursor;redraw()}
    $('in').onclick=()=>zoom(.6)
    $('out').onclick=()=>zoom(1.67)
    $('home').onclick=()=>{state.zoom=null;state.selected=-1;redraw();results()}
    $('full').onclick=()=>{state.full=!state.full;workspaceView()}
    $('export').onclick=exportDialog
    $('style').onclick=styleDialog
  }
  results()
  redraw()
}
function zoom(factor){
  const n=active.result.x.length-1,[a,b]=state.zoom||[0,n],mid=(a+b)/2
  const half=Math.max(1,Math.round((b-a)*factor/2))
  state.zoom=[Math.max(0,Math.floor(mid-half)),Math.min(n,Math.ceil(mid+half))]
  redraw()
}
function focusPeak(i){
  state.selected=state.selected===i?-1:i
  state.tab='peaks'
  const r=active.result
  if(state.zoom&&state.selected!==-1){
    const [a,b]=state.zoom,c=r.peaks[i].center
    if(c<r.x[a]||c>r.x[b])state.zoom=null
  }
  results();redraw()
  const tr=document.querySelector('tr.selected')
  if(tr)tr.closest('.scroll').scrollTop=Math.max(0,tr.offsetTop-tr.closest('table').offsetTop-90)
}
function redraw(){
  if(!$('plot')||!active?.result)return
  $('cursor').classList.toggle('active',state.cursor)
  const items=[['raw','原始数据','',style.color],['fits','拟合曲线','dashed',style.fit_color],['labels','峰值标记','point',style.color]]
  const legend=document.querySelector('.legend')
  legend.innerHTML=state.tab==='residual'?`<button><i style="--color:${style.color}"></i>拟合残差</button>`:items.map(([k,n,c,color])=>`<button data-series="${k}" class="${style[k]?'':'off'}" aria-pressed="${style[k]}"><i class="${c}" style="--color:${color}"></i>${n}</button>`).join('')
  legend.querySelectorAll('[data-series]').forEach(b=>b.onclick=()=>{
    const k=b.dataset.series
    if(k!=='labels'&&style[k]&&(!style.raw||!style.fits))return tell('至少保留一条曲线')
    style[k]=!style[k];redraw()
  })
  plot(active.result,active.settings,style,state,focusPeak)
}
function results(){
  const r=active.result,s=active.settings,peaks=r?.peaks||[],tab=state.tab
  const tabs=[['peaks','峰值列表'],...(s.kind==='XRD'?[['lattice','晶格分析']]:[]),['residual','拟合残差'],['data','数据预览']]
  $('results').innerHTML=`<div class="tablehead"><div class="tabs">${tabs.map(([k,label])=>`<button data-tab="${k}" class="${k===tab?'active':''}">${label}${k==='peaks'?`<small class="count">${peaks.length}</small>`:''}</button>`).join('')}</div>
   <button id="csv" title="导出 CSV">${icon('download',16)}导出 CSV</button></div><div id="rows"></div>`
  document.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>{
    if(!r&&b.dataset.tab!=='data')return tell('请先运行分析')
    state.tab=b.dataset.tab;results();redraw()
  })
  const units=r?.unit,v=s.y_unit
  const center=({XRD:'峰位 2θ',RC:'峰位 ω',NMR:'化学位移',XRR:'峰位 '+({q:'qz',theta:'θ','2theta':'2θ'}[s.xrr_axis])}[s.kind]||'峰位')+' ('+units+')'
  let headers,rows,extra='',table='',precision=[]
  if(tab==='data'){
    headers=active.data.columns;rows=active.data.rows
    extra=`<p class="hint">${number(rows.length)} 行 · ${headers.length} 列 · 仅预览前 200 行，CSV 包含全部数值行</p>`
  }else if(tab==='residual'){
    headers=[r.xlabel,r.ylabel,'拟合值 ('+v+')','残差 ('+v+')']
    rows=r.segments.flatMap(seg=>seg.y.map((fit,j)=>[r.x[seg.start+j],r.y[seg.start+j],fit,r.y[seg.start+j]-fit]))
    extra='<p class="hint">仅列出拟合窗口内的数据 · 残差 = 原始值 − 拟合值 · 预览前 200 行</p>'
  }else if(tab==='lattice'){
    headers=['#',center,'d (Å)','hkl','a (Å)','失配 (%)']
    rows=peaks.map((p,i)=>[i+1,p.center,p.d,p.hkl?.join(' '),p.a,p.mismatch])
    extra=`<div class="row"><b>立方晶系</b><span>λ = ${s.wavelength} Å</span><button id="hkl" class="outline" style="margin-left:auto">${icon('edit',15)}设置晶面指数</button></div>
    <p class="hint">${r.summary.a?`平均晶格常数 a = ${fmt(r.summary.a,6)} Å · ${s.reference?'参考值 '+s.reference+' Å · 平均失配 '+fmt(r.summary.mismatch,5)+'%':'未指定参考值'}`:'指定各峰的 h、k、l 后计算晶格常数。晶格失配还需要参考晶格常数。'}</p>`
  }else{
    const add={XRD:['晶面间距 d (Å)','d'],RC:['FWHM (″)','arcsec'],XRR:['qz (Å⁻¹)','q'],NMR:['FWHM (Hz)','hz']}[s.kind]
    headers=['#',center,'峰高 ('+v+')','FWHM ('+units+')',...(add?[add[0]]:[]),'峰面积 ('+v+'·'+units+')','R²']
    rows=peaks.map((p,i)=>[i+1,p.center,p.height,p.fwhm,...(add?[p[add[1]]]:[]),p.area,p.r2])
    precision=[0,4,2,4,...(add?[4]:[]),2,5]
    if(s.model==='Pseudo-Voigt'){
      headers.push('η')
      rows.forEach((row,i)=>row.push(peaks[i].eta))
    }
  }
  exportRows=[headers,...rows]
  const indexed=tab==='peaks'||tab==='lattice'
  const cell=(v,j)=>j===0&&indexed?`<span class="index">${v}</span>`:typeof v==='number'&&tab!=='data'?fmt(v,precision[j]??5):esc(v??'—')
  if(rows.length)table=`<div class="scroll"><table><thead><tr>${headers.map(h=>'<th>'+esc(h)+'</th>').join('')}</tr></thead><tbody>${rows.slice(0,200).map((row,i)=>`<tr ${indexed&&tab!=='lattice'?'data-peak="'+i+'"':''} class="${indexed&&state.selected===i?'selected':''}">${row.map((v,j)=>'<td>'+cell(v,j)+'</td>').join('')}</tr>`).join('')}</tbody></table></div>`
  $('rows').innerHTML=extra+(table||empty('暂无结果，请调整参数后重新分析'))
  if($('hkl'))$('hkl').onclick=latticeDialog
  document.querySelectorAll('[data-peak]').forEach(tr=>tr.onclick=()=>focusPeak(+tr.dataset.peak))
  $('csv').onclick=()=>csv(stem()+'_'+tab,exportRows)
}
function latticeDialog(){
  const {settings:s,result:r}=active
  const items=r.peaks.map((p,i)=>input('hkl'+i,fmt(p.center)+'°',p.hkl?.join(' '),'text','placeholder="h k l"')).join('')
  editForm('晶面指数与参考值',group([num('wavelength','波长 λ (Å)',s.wavelength,'required'),num('reference','参考晶格常数 (Å)',s.reference),num('tolerance','匹配容差 (°)',s.tolerance,'required')])+
  `<p>立方晶系，一阶布拉格反射。每个峰输入三个整数，例如 1 1 1。留空表示跳过。参数复用时，按峰位容差一对一匹配。</p><div class="grid three">${items}</div>`,values=>{
    const {wavelength,reference,tolerance}=values,indices=[]
    r.peaks.forEach((p,i)=>{
      const str=values['hkl'+i].trim()
      if(!str)return
      const hkl=str.split(/[\s,，]+/).map(Number)
      if(hkl.length!==3||!hkl.every(Number.isInteger)||!hkl.some(Boolean))throw Error('请输入非零的三个 Miller 指数，如 1 1 0')
      indices.push({position:p.center,hkl})
    })
    return applySettings({...s,wavelength,reference,tolerance,indices})
  },'计算','medium')
}
function styleDialog(){
  const s=style
  const html=group([num('width','宽度 (mm)',s.width,'required min="70" max="240"'),num('height','高度 (mm)',s.height,'required min="55" max="240"'),
    select('dpi','PNG 分辨率',{300:'300 dpi',600:'600 dpi',1200:'1200 dpi'},s.dpi),
    select('font','字体',{Sans:'DejaVu Sans',Serif:'DejaVu Serif'},s.font),
    num('size','字号 (pt)',s.size,'required min="6" max="20"'),num('linewidth','线宽 (pt)',s.linewidth,'required min="0.3" max="5"')],3)+
    group([input('title','图题（可选）',s.title),select('log','Y 轴刻度',{auto:'自动（正值 XRR 取对数）',linear:'线性',log:'对数'},s.log==null?'auto':s.log?'log':'linear')])+group([input('xlabel','X 轴标签',s.xlabel),input('ylabel','Y 轴标签',s.ylabel),
    input('color','原始曲线颜色',s.color,'color'),input('fit_color','拟合曲线颜色',s.fit_color,'color')])+
    group([check('raw','原始数据',s.raw),check('fits','拟合曲线',s.fits),check('labels','数值标注',s.labels),
    check('grid','导出网格线',s.grid),check('legend','导出图例',s.legend),check('transparent','透明背景',s.transparent)],3)+
    '<p>图形设置在各文件间共享。轴标签留空时自动取值。论文图的尺寸、字体和版式请在导出预览中核对。</p>'
  editForm('图形设置',html,async values=>{
    if(!values.raw&&!values.fits)throw Error('至少保留一条曲线')
    values.log=values.log==='auto'?null:values.log==='log'
    if(values.log&&route==='workspace'&&active.result.y.some(v=>v<=0))throw Error('对数坐标需要所有 Y 值为正')
    const checked=await request('validate',{settings:active.settings,style:{...values,dpi:+values.dpi}})
    style=checked.style
    render()
  },'应用设置','medium')
  $('cancel').textContent='恢复默认'
  $('cancel').onclick=()=>{style={...config.style};close();render()}
}
async function exportDialog(){
  const view=route==='matrix'?'matrix':state.tab==='residual'?'residual':'curve'
  const payload={job:job(),style,view,selection}
  modal('导出图形',`<div class="stack"><div id="preview"><i class="spinner"></i></div>
    ${select('format','文件格式',formats,format)}
    <p>${style.width} × ${style.height} mm · ${style.dpi} dpi (PNG) · ${style.size} pt · 全部分析范围</p></div>`,
    '<button class="outline" id="adjust">图形设置</button><button class="primary" id="download">'+icon('download',16)+'下载图形</button>','medium')
  $('adjust').onclick=()=>{close();styleDialog()}
  const btn=$('download'),preview=$('preview')
  btn.onclick=async()=>{
    format=$('modal').querySelector('select').value
    btn.disabled=true
    try{
      const blob=await request('figure',{...payload,fmt:format},true)
      save(stem()+'_'+view+'.'+format,blob)
      close()
    }catch(e){fail(e)}finally{btn.disabled=false}
  }
  try{
    const img=await request('figure',{...payload,fmt:'svg'},true)
    if(!preview.isConnected)return
    if(previewUrl)URL.revokeObjectURL(previewUrl)
    previewUrl=URL.createObjectURL(img)
    preview.innerHTML='<img src="'+previewUrl+'" alt="矢量图预览">'
  }catch(e){preview.textContent=e.message;btn.disabled=true}
}
function presetDialog(){
  const entries=stored()
  const list=Object.keys(entries).map((k,i)=>`<div class="row"><b class="truncate">${esc(k)}</b><button class="text-action" style="margin-left:auto" data-use="${i}">应用</button><button class="tool" title="删除方案" data-delete="${i}">${icon('trash',16)}</button></div>`).join('')
  modal('参数方案',`<div class="stack"><p>将当前分析参数和图形设置保存到本机浏览器，不包含谱线数据。可通过 JSON 文件迁移。</p>
  ${input('name','方案名称',short[active.settings.kind]+' · '+active.settings.model,'text','maxlength="80"')}
  <button class="primary" id="localSave">${icon('save',16)}保存当前方案</button>
  <div class="grid"><button class="outline" id="jsonOut">导出 JSON</button><button class="outline" id="jsonIn">导入 JSON</button><input id="jsonFile" type="file" hidden accept=".json"></div>
  <h3>已保存的方案</h3>${list||'<p>暂无本地方案</p>'}</div>`)
  const current=()=>({settings:draft(),style})
  const persist=()=>localStorage.setItem('peaklab.settings.v1',JSON.stringify(entries))
  $('localSave').onclick=async()=>{
    try{
      const name=$('modal').querySelector('input[name=name]').value.trim()
      if(!name||name==='__proto__')throw Error('请输入有效名称')
      if(Object.hasOwn(entries,name)&&!confirm('覆盖同名方案？'))return
      entries[name]=await request('validate',current())
      persist();presetDialog();tell('方案已保存')
    }catch(e){fail(e)}
  }
  $('jsonOut').onclick=()=>save(stem()+'_preset.json',JSON.stringify(current(),null,2))
  $('jsonIn').onclick=()=>$('jsonFile').click()
  async function apply(preset){
    await applySettings(preset.settings||preset,preset.style||style)
    close()
  }
  $('jsonFile').onchange=async e=>{
    try{await apply(JSON.parse(await e.target.files[0].text()))}catch(e){fail(e)}
  }
  document.querySelectorAll('[data-use]').forEach(b=>b.onclick=()=>apply(Object.values(entries)[b.dataset.use]).catch(fail))
  document.querySelectorAll('[data-delete]').forEach(b=>b.onclick=()=>{
    delete entries[Object.keys(entries)[b.dataset.delete]];persist();presetDialog()
  })
}
async function matrixView(){
  const f=active
  $('controls').innerHTML=`<div class="section-title"><h2>${icon('matrix')}矩阵参数</h2></div>
   <div class="pad stack">${selectFile()}<h3>参与计算的数据列</h3><div class="stack" id="columns">
   ${f.data.columns.map((c,i)=>check('c'+i,esc(c),selection.includes(i))).join('')}</div>
   <p class="hint">每对变量分别剔除缺失值。常量列或有效样本不足时显示「—」。</p>
   <button id="calculate" class="primary">${icon('play',16)}计算相关性</button></div>`
  $('controls').querySelector('select').onchange=e=>choose(files[e.target.value])
  $('calculate').onclick=()=>{
    const idx=[...$('columns').querySelectorAll('input:checked')].map(e=>+e.name.slice(1))
    if(idx.length<2||idx.length>24)return tell('请选择 2–24 列',true)
    selection=idx;matrixView()
  }
  $('content').innerHTML='<section class="card">'+busy+'</section>'
  const current=selection
  const result=await request('correlation',{data:f.data,selection:current})
  if(active!==f||current!==selection||route!=='matrix')return
  matrix=result
  const {labels,counts}=matrix
  function cell(v,i,j){
    const color=v>0?[199,51,78]:[46,86,174]
    const rgb=color.map(c=>Math.round(247+(c-247)*Math.abs(v)))
    return `<div class="cell" style="background:rgb(${rgb.join(',')});color:${Math.abs(v)>.65?'white':'#33354d'}" title="${esc(labels[i])} × ${esc(labels[j])} · r = ${fmt(v,6)} · n = ${counts[i][j]}">${fmt(v,2)}</div>`
  }
  const label=n=>`<div class="mlabel" title="${esc(n)}">${esc(n)}</div>`
  const content=matrix.matrix.map((row,i)=>label(labels[i])+row.map((v,j)=>cell(v,i,j)).join('')).join('')
  $('content').innerHTML=`<section class="card"><div class="charthead"><h2>Pearson 相关性矩阵</h2>${diagramButtons()}</div>
   <div class="bodypad"><div class="row"><strong class="truncate">${esc(f.data.name)}</strong><button class="outline" id="csv">${icon('download',16)}导出 CSV</button></div>
   <div class="matrix" style="max-width:${Math.min(920,labels.length*98+130)}px;margin:auto;grid-template-columns:96px repeat(${labels.length},minmax(68px,1fr))"><div></div>${labels.map(label).join('')}${content}</div>
   <div class="scale">−1<span></span>+1</div><p class="hint">${icon('info',16)}悬停查看每对变量的 r 与有效样本数 n。相关性不能说明因果关系。</p></div></section>`
  $('csv').onclick=()=>csv(stem()+'_pearson',[['Pearson r',...labels],...matrix.matrix.map((row,i)=>[labels[i],...row]),[],['n',...labels],...counts.map((row,i)=>[labels[i],...row])])
  $('style').onclick=styleDialog
  $('export').onclick=exportDialog
}
function batchView(){
  const enabled=[...batchSet]
  $('controls').innerHTML=`<div class="section-title"><h2>${icon('layers')}批量参数</h2></div>
    <div class="pad stack">${select('source','分析参数来源',{each:'各文件已应用的参数',same:'统一使用当前文件的参数'},batchSame?'same':'each')}
    ${batchSame?selectFile():''}${select('format','图片格式',formats,format)}
    ${check('overlay','生成归一化叠加图',batchOverlay)}
    <p class="hint">叠加图需至少两条同类型、同横轴单位的谱线。</p>
    <button class="outline" id="style">${icon('sliders',16)}图形设置</button>
    <button class="primary" id="batchRun">${icon('play',16)}批量处理并下载 (${enabled.length})</button></div>`
  $('content').innerHTML=`<section class="card batch"><div class="charthead"><h2>批量处理 <small class="count">${enabled.length} / ${files.length}</small></h2>
    <div class="actions"><button class="text-action" id="groupPlots">自动组图</button><button class="outline" id="addFiles">${icon('plus',16)}添加文件</button></div></div>
    <div class="bodypad stack"><p class="hint">每个文件生成独立的谱图、峰表、拟合序列及参数。下载的 ZIP 包中含 summary.csv 汇总表和图形设置。</p>
    <div class="scroll"><table><thead><tr><th><input id="all" type="checkbox" aria-label="全选" ${enabled.length===files.length?'checked':''}></th>
    <th>文件名</th><th>类型</th><th>数据点</th><th>峰型</th><th>突出度</th><th>间距</th></tr></thead><tbody>
    ${files.map((f,i)=>{
      const s=batchSame?active.settings:f.settings
      return `<tr><td><input data-include="${i}" aria-label="选择 ${esc(f.data.name)}" type="checkbox" ${batchSet.has(f)?'checked':''}></td>
      <td>${esc(f.data.name)}</td><td>${s.kind}</td><td>${number(f.data.rows.length)}</td><td>${s.model}</td><td>${s.prominence}%</td><td>${s.distance}</td></tr>`
    }).join('')}</tbody></table></div>
    ${batchSame?notice('将覆盖本次批处理的类型、单位、列号、晶面指数等参数。请确保所有选中文件使用相同的测量方式和数据格式。'):''}
    <div id="batchStatus"></div></div></section>`
  $('addFiles').onclick=importModal
  $('groupPlots').onclick=()=>{
    if(![1,2,4,6].includes(enabled.length))return tell('请勾选 1、2、4 或 6 份数据后组图',true)
    importedFiles(enabled);active=enabled[0];location.hash='studio'
  }
  $('all').onchange=e=>{batchSet=new Set(e.target.checked?files:[]);batchView()}
  document.querySelectorAll('[data-include]').forEach(c=>c.onchange=()=>{
    const f=files[c.dataset.include]
    if(c.checked)batchSet.add(f);else batchSet.delete(f)
    batchView()
  })
  $('style').onclick=styleDialog
  $('controls').onchange=e=>{
    const {name,value,checked}=e.target
    if(name==='source'){batchSame=value==='same';batchView()}
    if(name==='format')format=value
    if(name==='overlay')batchOverlay=checked
    if(name==='dataset')choose(files[value])
  }
  const btn=$('batchRun'),status=$('batchStatus')
  btn.onclick=async()=>{
    if(enabled.length<1||enabled.length>50)return tell('请选择 1–50 个文件',true)
    btn.disabled=true
    status.innerHTML=busy
    const jobs=enabled.map(f=>({data:f.data,settings:batchSame?active.settings:f.settings}))
    try{
      const zip=await request('batch',{jobs,fmt:format,style,overlay:batchOverlay},true)
      save('PeakLab_results.zip',zip)
      status.innerHTML='<div class="hint">'+icon('check')+'结果包已生成。请查看 summary.csv 中各文件的状态和警告。</div>'
    }catch(e){status.innerHTML=notice(e.message)}
    finally{btn.disabled=false}
  }
}
function render(){
  document.body.classList.toggle('studio',route==='studio')
  renderFiles()
  $('controls').onchange=null
  $('controls').hidden=!active
  $('presets').disabled=!active
  if(!active){
    $('content').innerHTML='<section class="card">'+empty('导入实验数据，或加载模拟示例开始分析<button class="primary" id="start">导入数据</button>')+'</section>'
    $('start').onclick=importModal
    return
  }
  if(route==='studio')studio({files,active,config,renderFiles,setActive:f=>{
    active=f;selection=f.data.columns.slice(0,12).map((_,i)=>i);renderFiles()
  },add:payload=>{const f=makeFile(payload,active.sample);importedFiles([f]);choose(f)},spectrum:payload=>{
    if(payload)active=makeFile(payload,active.sample)
    Object.assign(state,{tab:'peaks',zoom:null,selected:-1})
    location.hash='workspace'
  },guide,importModal})
  else if(route==='batch')batchView()
  else if(route==='matrix')matrixView().catch(fail)
  else workspace().catch(fail)
}
async function navigate(){
  route=['matrix','batch','workspace'].includes(location.hash.slice(1))?location.hash.slice(1):'studio'
  document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('active',a.hash==='#'+route))
  state.full=false
  if(route==='matrix'&&active?.sample&&active.data.columns.length===2){
    const f=files.find(f=>f.data.columns.length>2)||await loadExample(config.examples[4])
    if(route==='matrix')choose(f)
  }else if(!['matrix','studio'].includes(route)&&active?.sample&&active.data.name===config.examples[4]&&files.length>1){
    batchSet.delete(active)
    choose(files.find(f=>f!==active))
  }else render()
}
async function init(){
  document.querySelectorAll('[data-icon]').forEach(el=>el.insertAdjacentHTML('afterbegin',icon(el.dataset.icon)))
  config=await request('config')
  style={...config.style}
  studioStart(config)
  $('import').onclick=importModal
  $('fileinput').onchange=e=>{upload([...e.target.files]);e.target.value=''}
  $('guide').onclick=guide
  $('presets').onclick=()=>{try{if(route==='studio')studioPreset();else presetDialog()}catch(e){fail(e)}}
  window.ondragover=e=>{if(!e.dataTransfer.types.includes('Files'))return;e.preventDefault();$('drop').hidden=false}
  window.ondragleave=e=>{if(!e.relatedTarget)$('drop').hidden=true}
  window.ondrop=e=>{e.preventDefault();$('drop').hidden=true;if(e.dataTransfer.files.length)upload([...e.dataTransfer.files])}
  window.onclick=e=>{
    const menu=e.target.closest('[data-menu]'),file=e.target.closest('[data-file]')
    if(menu)fileMenu(+menu.dataset.menu,menu);else $('context').hidden=true
    if(file)choose(files[file.dataset.file])
  }
  window.addEventListener('scroll',()=>$('context').hidden=true,true)
  window.onkeydown=e=>{
    if(e.key==='Escape'&&!$('modal').open){
      if(state.full)$('full')?.click()
      document.querySelector('.canvasCard.large')?.classList.remove('large')
      $('context').hidden=true
    }
  }
  window.onresize=redraw
  window.onhashchange=()=>navigate().catch(fail)
  const initial=await Promise.all(config.examples.slice(0,4).map(name=>request('example?name='+encodeURIComponent(name))))
  initial.forEach(p=>makeFile(p,true))
  active=files[0]
  selection=[0,1]
  await navigate()
}
init().catch(e=>{$('content').innerHTML=notice(e.message);fail(e)})
