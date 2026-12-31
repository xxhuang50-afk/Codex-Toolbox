import {$,esc,icon,tool,select,input,num,check,fields,tell,fail,request,save,csv,close,modal,fmt,number} from './ui.js'
import {extractImage} from './trace.js'

let app,config,design,panels=[],selected=0,columns=2,tab='style',bottom='data',pending=null
let revision=0,timer,lastProof,command='',message='',format='svg',model=false,placeMode=false
const undo=[],redo=[]
const letters='abcdef'
const opGroups={
  '清洗与取样':['range','drop','interpolate','sort','iqr','resample'],
  '平滑与去噪':['sg','median','mean','gauss','fft'],
  '基线与尺度':['asls','linear','minmax','zscore','center'],
  '函数与微积分':['formula','abs','sqrt','log','derivative','integral']
}
const plotGroups={'基础绘图':['line','scatter','bar','area','hist','box','violin'],'分析建模':['linear','fit','corr','pca','cluster','predict','classify']}
const details={
  sg:'在每个奇数窗口内拟合局部多项式，保留中心点。窗口过宽可能抹平窄峰。',
  median:'用邻域中位数替代采样点，适合孤立尖刺。',mean:'窗口内取算术平均，可能使峰变宽。',
  gauss:'按高斯权重对邻域采样点求平均，σ 越大越平滑。',fft:'保留低于截止频率的傅里叶分量，要求 X 等间距。硬截断可能引起振铃。',
  asls:'迭代拟合非对称最小二乘基线并相减。λ 越大基线越平滑，p 通常取 0.001–0.1。',
  linear:'减去首尾两点连线，适合近线性背景。',minmax:'将 Y 缩放到 [0,1]，原始数据保留。',zscore:'减去均值后除以总体标准差。',center:'从每个值中减去均值。',
  log:'只接受正值，以 10 为底。',sqrt:'对每个非负数开平方。',abs:'取绝对值。',derivative:'基于真实 X 间距求数值导数，会放大噪声。',integral:'用梯形法沿 X 累计积分，保留方向。',
  formula:'用 x、y 或 c1、c2…引用当前步骤的列。支持 + − * / ^、sqrt、ln、log10、abs、exp、sin、cos、mean、std、min、max。逐列替换所选 Y。',
  range:'包含边界，留空表示不限。Y 筛选以首个所选 Y 为准。',drop:'剔除 X 或任一所选 Y 缺失的行。',interpolate:'按 X 线性插值填补所选 Y，端点外使用最近有效值。',sort:'将所有数据行按 X 从小到大稳定排序。',
  iqr:'剔除任一所选 Y 超出 1.5 倍四分位距围栏的行。请勿把真实峰误当离群点。',resample:'在首尾 X 之间均匀插值所有数值列，分类标签会移除。'
}
const kindHelp={
  pca:'将 X 和勾选的 Y 标准化后投影到两个主成分。',
  cluster:'在标准化后的 X、Y 特征空间做 K-means，按前两个主成分显示。',
  predict:'以 X 为预测目标、选中的 Y 为特征，使用随机森林做五折样本外回归。',
  classify:'X 为数字类别，每类至少 5 行。所选 Y 为特征。显示分层五折混淆矩阵。',
  fit:'按谱线分析中已应用的参数拟合首个 Y。',linear:'各 Y 独立做最小二乘直线拟合。',corr:'计算 X 及所有勾选 Y 的 Pearson 系数。',image:'保留图像比例。可提取曲线或切换至折线图查看列平均灰度。'
}
const here=()=>panels[selected]
const source=()=>here().file
const result=p=>p.output?.data||p.file.data
const numOpts=arr=>Object.fromEntries(arr.map(item=>[item,item]))
const summary=s=>({
  sg:`${s.window||11} 点 · ${s.order||2} 阶`,median:`${s.window||11} 点`,mean:`${s.window||11} 点`,fft:`${Math.round(100*(s.cutoff??.2))}% Nyquist`,
  gauss:`σ = ${s.sigma??2}`,formula:s.expr,range:`${s.low??'−∞'} … ${s.high??'∞'}`,resample:`${s.count||1000} 点`,asls:`λ = ${s.lam||1e5}`
}[s.op]||'')
const hint=t=>`<p class="hint">${esc(t)}</p>`
const warn=t=>t?`<p class="notice">${esc(t)}</p>`:''
const actions=(a='应用')=>`<button id="back" class="outline">取消</button><button id="ok" class="primary">${a}</button>`
const group=(...items)=>`<div class="grid">${items.join('')}</div>`
const pick=(obj,k,label,opts)=>select(k,label,opts,obj[k])
const field=(obj,k,label,attrs='')=>num(k,label,obj[k],attrs)
const toggle=(obj,k,label)=>check(k,label,obj[k])
const bind=(sel,fn,root=document)=>root.querySelectorAll(sel).forEach((b,i)=>b.onclick=e=>fn(b,i,e))
const controls=()=>$('controls')
const styled=()=>design.colors.length?design.colors:config.palettes[design.palette]
const optNames=f=>f.data.columns.map((c,i)=>`${i+1} · ${c}`)
function panel(file){
  const {data,settings}=file
  let kind=file.image?'image':'line'
  if(!file.image&&settings.kind==='XY'){
    if(data.categories.length&&data.rows.length<=100)kind='bar'
    else if(data.rows.length<180)kind='scatter'
  }
  return {file,kind,x:settings.x,ys:[settings.y],steps:[],notes:[],scale:'auto',title:'',xlabel:'',ylabel:'',
    reverse:settings.kind==='NMR',bins:20,k:3,categories:true,error:null,compare:false}
}
function initialDesign(n){
  return {...structuredClone(config.design),grid:true,palette:'Nature',width:n===1?160:186,
    height:({1:94,2:79,4:128,6:145})[n],size:n===1?11:9,ticksize:n===1?9.5:8,
    linewidth:n===1?1.35:1.05}
}
export function studioStart(cfg){config=cfg;design=initialDesign(4)}
export function importedFiles(files){pending=files}
function resizeLayout(n,pool=app.files,reset=false){
  const base=reset?[]:panels.slice()
  const first=reset?panel(pool[0]):here()
  if(n===1)panels=[first]
  else{
    if(base.length>n&&!base.slice(0,n).includes(first))base[0]=first
    panels=base.slice(0,n)
    const available=pool.filter(f=>!panels.some(p=>p.file===f))
    while(panels.length<n){
      const f=available.shift()
      if(f){panels.push(panel(f));continue}
      const dup=panels[panels.length%Math.max(1,pool.length)]||first
      const copy=clonePanel(dup)
      const alternatives=dup.file.image?['image','line','hist','box','scatter','area']:['line','scatter','hist','box','area','violin']
      copy.kind=alternatives.find(k=>!panels.some(p=>p.file===dup.file&&p.kind===k))||dup.kind
      copy.notes=[]
      panels.push(copy)
    }
  }
  selected=Math.max(0,panels.indexOf(first))
  columns=({1:1,2:2,4:2,6:3})[n]
  const layout=initialDesign(n)
  Object.assign(design,{width:layout.width,height:layout.height})
  if(reset)Object.assign(design,{size:layout.size,ticksize:layout.ticksize,linewidth:layout.linewidth})
}
function clonePanel(p){
  const {file,output,...spec}=p
  return {...structuredClone(spec),file,output}
}
function snapshot(){
  return {design:structuredClone(design),selected,columns,panels:panels.map(clonePanel)}
}
function remember(){
  undo.push(snapshot())
  if(undo.length>20)undo.shift()
  redo.length=0
}
function restore(s){
  design=s.design;panels=s.panels;columns=s.columns;selected=s.selected
}
function history(from,to){
  if(!from.length)return
  to.push(snapshot());restore(from.pop())
  message='';paint()
}
async function compute(p){
  const output=await request('process',{data:p.file.data,x:p.x,ys:p.ys,steps:p.steps})
  p.output=output
}
async function updateSteps(steps,overrides={}){
  const p=here(),next={...p,...overrides,steps}
  await compute(next)
  if(p!==here())return
  remember()
  const detect=steps.some(s=>['sg','gauss','median','mean','fft'].includes(s.op))
  next.compare=detect&&steps.every(s=>['sg','gauss','median','mean','fft','range','sort','drop','interpolate'].includes(s.op))
  if(steps.length&&next.kind==='image')next.kind='line'
  Object.assign(p,next)
  bottom=steps.length?'report':'data'
  paint()
}
function setCurrent(i){
  selected=i;placeMode=false;message=''
  app.setActive(source())
  showFlow();inspector();showBottom();panelBar();showSummary();showAssistant()
  const p=here()
  if(!p.output)compute(p).then(()=>{if(p===here()&&$('insights'))showBottom()}).catch(fail)
}
function safe(action){return (...args)=>Promise.resolve().then(()=>action(...args)).catch(fail)}
export function studio(ctx){
  app=ctx
  if(!panels.length||pending){
    const files=pending||app.files
    const n=[2,4,6].includes(files.length)?files.length:1
    resizeLayout(n,files,true)
    pending=null
    tab=files[0].image?'data':'style'
    bottom='data'
    undo.length=redo.length=0
    message=''
  }
  if(panels.some(p=>!app.files.includes(p.file))){
    panels=panels.map(p=>app.files.includes(p.file)?p:panel(app.active))
    undo.length=redo.length=0
  }
  if(source()!==ctx.active){
    message=''
    const i=panels.findIndex(p=>p.file===ctx.active)
    if(i>=0)selected=i
    else{
      remember()
      panels[selected]=panel(ctx.active)
    }
    tab='data'
  }
  paint()
}
function paint(){
  if(!document.body.classList.contains('studio'))return
  app.setActive(source())
  placeMode=false
  $('content').innerHTML=`<div id="studioMain">
    <section class="card canvasCard">
    <div class="canvasHead"><h2>绘图画布</h2><div class="layouts">${[1,2,4,6].map(n=>`<button title="自动排列 ${n} 幅图" data-layout="${n}" class="${n===panels.length?'active':''}"><i class="layoutIcon cells${n}">${'<i></i>'.repeat(n)}</i>${n===1?'单':n}图</button>`).join('')}</div>
    <div class="row">${tool('undoFlow','undo','撤销上一步')}${tool('redoFlow','undo','重做')}<button class="primary" id="exportPlate">${icon('download',16)}导出</button></div></div>
    <div class="panelBar" id="panelBar"></div>
    <div class="paper" id="paper"><div id="sheet" style="aspect-ratio:${design.width}/${design.height}">
    <img id="proof" alt="绘图预览" hidden><div id="hotspots"></div></div><i id="loading" class="spinner"></i></div>
    <div id="chartInfo"></div>
    </section>
    <section class="card assistantBox" id="assistant"></section>
    <section class="card results" id="insights"></section>
  </div><section class="card inspector" id="inspector"></section>`
  $('undoFlow').disabled=!undo.length
  $('redoFlow').disabled=!redo.length
  $('undoFlow').onclick=()=>history(undo,redo)
  $('redoFlow').onclick=()=>history(redo,undo)
  $('exportPlate').onclick=exportPlate
  bind('[data-layout]',b=>{
    const n=+b.dataset.layout
    if(n===panels.length)return
    remember()
    const pool=app.files.filter(f=>f.sample===source().sample)
    resizeLayout(n,pool)
    paint()
  })
  panelBar();inspector();showFlow();showAssistant();showBottom()
  preview()
  const p=here()
  if(!p.output)compute(p).then(()=>{if(p===here()&&$('insights'))showBottom()}).catch(fail)
}
function panelBar(){
  $('panelBar').innerHTML=`<div class="row panelChoose">${panels.length>1?panels.map((p,i)=>`<button title="${esc(p.file.data.name)}" data-slot="${i}" class="${i===selected?'active':''}">${letters[i]}</button>`).join(''):''}
    <strong class="truncate">${esc(source().data.name)}</strong></div>
    <div class="row tools">${source().image?'<button class="text-action" id="trace">提取曲线</button>':''}
    <button id="chartType">${icon(here().kind==='scatter'?'scatter':here().kind==='bar'?'bar':'chart',16)}${config.kinds[here().kind]} ${icon('down',13)}</button>
    ${tool('addNote','text','添加文字框')}${tool('enlarge','expand','放大画布')}</div>`
  bind('[data-slot]',b=>setCurrent(+b.dataset.slot))
  $('addNote').onclick=()=>{tab='note';inspector();$('noteText').focus()}
  $('chartType').onclick=plotDialog
  $('enlarge').onclick=()=>$('paper').closest('.canvasCard').classList.toggle('large')
  if($('trace'))$('trace').onclick=trace
}
function plate(fmt='preview'){
  return {columns,fmt,design,panels:panels.map(p=>{
    const {file,output,compare,steps,...opts}=p
    return {...opts,steps,data:result(p),settings:file.settings,image:p.kind==='image'?file.image:null,compare:compare?file.data:null}
  })}
}
function showSummary(){
  const p=here()
  if(!$('chartInfo'))return
  const metric=p.output?.reports?.flatMap(r=>r.metrics)?.at(-1)
  const brief=lastProof?.reports?.[selected]||''
  const repeats=panels.length>new Set(panels.map(panel=>panel.file)).size
  const text=brief|| (metric?`估计噪声降低 ${fmt(metric.rate,1)}% · 估计 SNR ${fmt(metric.snr_in,1)} → ${fmt(metric.snr_out,1)} dB`:
    p.file.image?'原图可直接组图，也可选择「提取曲线」':repeats?'部分子图使用同一份数据的不同视图，可在「数据」中更换文件':panels.length>1?'点击子图切换编辑，左侧文件可替换当前子图':'从左侧添加处理步骤，或在下方输入指令')
  $('chartInfo').innerHTML=`<div class="hint">${icon('info',15)}<span>${esc(text)}</span></div><small>${design.width} × ${design.height} mm</small>`
}
function preview(delay=0){
  const seq=++revision
  clearTimeout(timer)
  lastProof=null
  $('loading').hidden=false
  $('exportPlate').disabled=true
  $('hotspots').replaceChildren()
  $('chartInfo').innerHTML=''
  $('sheet').style.setProperty('--ratio',design.width/design.height)
  $('sheet').style.aspectRatio=`${design.width}/${design.height}`
  timer=setTimeout(async()=>{
    try{
      const proof=await request('plate?vector=1',plate())
      if(seq!==revision||!$('proof'))return
      lastProof=proof
      $('proof').src='data:image/svg+xml;base64,'+proof.src
      $('proof').hidden=false
      $('exportPlate').disabled=false
      showSummary();hotspots()
    }catch(e){
      if(seq!==revision||!$('proof'))return
      $('proof').hidden=true
      $('hotspots').innerHTML=warn(e.message)
      $('chartInfo').innerHTML=warn(e.message)
    }finally{if(seq===revision&&$('loading'))$('loading').hidden=true}
  },delay)
}
function hotspots(){
  if(!lastProof)return
  $('hotspots').innerHTML=lastProof.rects.map(([x,y,w,h],i)=>`<div data-rect="${i}" class="hot ${placeMode?'place':''}" style="left:${100*x}%;bottom:${100*y}%;width:${100*w}%;height:${100*h}%">
    ${panels[i].notes.map((note,j)=>`<span data-note="${j}" title="拖动 · ${esc(note.text)}" style="left:${note.x*100}%;bottom:${note.y*100}%;width:${Math.max(34,note.text.length*9)}px"></span>`).join('')}</div>`).join('')
  document.querySelectorAll('[data-rect]').forEach((rect,i)=>{
    const position=e=>{
      const b=rect.getBoundingClientRect(),bound=v=>Math.min(.99,Math.max(.01,v))
      return {x:bound((e.clientX-b.left)/b.width),y:bound((b.bottom-e.clientY)/b.height)}
    }
    rect.onclick=e=>{
      if(e.target!==rect)return
      if(placeMode){
        const note=noteDraft()
        if(!note)return
        remember()
        panels[i].notes.push({...note,...position(e)})
        selected=i;placeMode=false;message='';paint()
      }else setCurrent(i)
    }
    rect.querySelectorAll('[data-note]').forEach((el,j)=>{
      const note=panels[i].notes[j]
      el.onpointerdown=e=>{
        e.stopPropagation();el.setPointerCapture(e.pointerId);el.textContent=note.text
        el.onpointermove=ev=>{
          const c=position(ev)
          el.style.left=c.x*100+'%';el.style.bottom=c.y*100+'%'
        }
        el.onpointerup=ev=>{
          remember();Object.assign(note,position(ev))
          selected=i;tab='note';paint()
        }
        el.onpointercancel=hotspots
      }
    })
  })
}
function plotDialog(){
  modal('选择图形',Object.entries({...plotGroups,...(source().image?{'图片':['image']}: {})}).map(([name,kinds])=>`<h3>${name}</h3><div class="kindGrid">${kinds.map(k=>`<button data-kind="${k}" class="${here().kind===k?'active':''}">${icon(({scatter:'scatter',bar:'bar',hist:'bar',pca:'scatter',cluster:'scatter',linear:'scatter',corr:'matrix',classify:'matrix',image:'image'})[k]||'chart')}${config.kinds[k]}</button>`).join('')}</div>`).join(''),'','medium')
  bind('[data-kind]',b=>{close();setKind(b.dataset.kind)})
}
function setKind(k){
  remember()
  here().kind=k
  tab='data';paint()
}
function trace(){extractImage(source(),payload=>{
  app.add(payload)
})}
function showFlow(){
  const p=here()
  controls().innerHTML=`<div class="section-title"><h2>${icon('flow')}处理流程</h2><button class="text-action" id="addStep">${icon('plus',15)}步骤</button></div>
    <div class="flowList">
    <button id="nodeData" class="node"><i>${icon('table',17)}</i><span>选择数据<small>${number(p.file.data.rows.length)} 行 · ${p.file.data.columns.length} 列</small></span>${icon('right',14)}</button>
    ${p.steps.map((s,i)=>`<button class="node" data-step="${i}"><i>${icon('sliders',17)}</i><span>${config.ops[s.op]}<small>${esc(summary(s))}</small></span>${icon('edit',14)}</button>`).join('')}
    <button class="node add" id="processNode"><i>${icon('plus',16)}</i><span>添加处理步骤<small>清洗 · 去噪 · 变换</small></span></button>
    <button class="node end" id="nodePlot"><i>${icon('chart',17)}</i><span>${config.kinds[p.kind]}<small>${number(result(p).rows.length)} 行 · ${panels.length} 幅图</small></span>${icon('right',14)}</button>
    </div>
    <div class="flowEnd"><button class="outline" id="spectrum">${icon('chart',16)}送至谱线分析</button></div>`
  $('addStep').onclick=$('processNode').onclick=stepDialog
  $('nodeData').onclick=()=>{tab='data';inspector()}
  $('nodePlot').onclick=plotDialog
  bind('[data-step]',b=>stepDialog(+b.dataset.step))
  $('spectrum').onclick=()=>{
    const s=p.file.settings
    if(!p.steps.length&&s.x===p.x&&s.y===p.ys[0])return app.spectrum()
    const settings={...s,x:p.x,y:p.ys[0],log_detect:false}
    if(p.steps.some(s=>['minmax','zscore','log','derivative','integral','formula','sqrt'].includes(s.op)))settings.y_unit='a.u.'
    app.spectrum({settings,data:{...result(p),name:'处理_'+p.file.data.name},notices:['来自可视化工作台，请核对单位及处理对峰宽的影响。']})
  }
}
function stepDialog(idx){
  const p=here(),editing=Number.isInteger(idx)
  const current=editing?p.steps[idx]:{op:'sg'}
  const groups=Object.entries(opGroups).map(([label,keys])=>`<optgroup label="${label}">${keys.map(k=>`<option value="${k}" ${current.op===k?'selected':''}>${config.ops[k]}</option>`).join('')}</optgroup>`).join('')
  modal(editing?'编辑处理步骤':'添加处理步骤',`<form id="stepform" class="stack"><label>处理方式<select name="op" id="method">${groups}</select></label><div class="stack" id="stepArgs"></div>
  ${hint('对当前子图所选 Y 生效，保留原始数据。可在流程中调整顺序。')}</form>`,
  (editing?'<button class="danger" id="deleteStep">移除</button><button id="moveUp">上移</button><button id="moveDown">下移</button>':'')+actions('应用到图'))
  function args(){
    const op=$('method').value,s=op===current.op?current:{}
    let html=''
    if(['sg','median','mean'].includes(op))html=num('window','窗口（奇数点）',s.window??11,'required min="3" max="501"')
    if(op==='sg')html=group(html,num('order','多项式阶数',s.order??2,'required min="1" max="6"'))
    if(op==='gauss')html=num('sigma','标准差 σ（点）',s.sigma??2,'required')
    if(op==='fft')html=num('cutoff','截止频率 / Nyquist 频率（0–1）',s.cutoff??.2,'required')
    if(op==='asls')html=group(num('lam','平滑惩罚 λ',s.lam??100000,'required'),num('asym','非对称权重 p',s.asym??.01,'required'))
    if(op==='range')html=select('axis','筛选列',{x:'X',y:'首个 Y'},s.axis||'x')+group(num('low','下限',s.low),num('high','上限',s.high))
    if(op==='formula')html=input('expr','f(x, y) =',s.expr||'y / max(y)','text','required maxlength="150"')
    if(op==='resample')html=num('count','目标采样点数',s.count||1000,'required')
    $('stepArgs').innerHTML=html+hint(details[op])
  }
  $('method').onchange=args;args()
  $('back').onclick=close
  async function submit(steps){
    await updateSteps(steps)
    close()
  }
  if(editing){
    $('deleteStep').onclick=safe(()=>submit(p.steps.filter((_,i)=>i!==idx)))
    for(const [id,n] of [['moveUp',idx-1],['moveDown',idx+1]]){
      $(id).disabled=n<0||n>=p.steps.length
      $(id).onclick=safe(()=>{const steps=[...p.steps];[steps[idx],steps[n]]=[steps[n],steps[idx]];return submit(steps)})
    }
  }
  $('ok').onclick=()=>$('stepform').requestSubmit()
  $('stepform').onsubmit=e=>{
    e.preventDefault()
    const steps=[...p.steps]
    steps[editing?idx:steps.length]=fields(e.target)
    $('ok').disabled=true
    submit(steps).catch(err=>{fail(err);$('ok').disabled=false})
  }
}

function inspector(){
  const p=here(),s=design,base=$('inspector')
  base.innerHTML=`<div class="tabs">${[['style','样式','palette'],['data','数据','sliders'],['note','标注','text']].map(([k,l,i])=>`<button data-pane="${k}" class="${tab===k?'active':''}">${icon(i,16)}${l}</button>`).join('')}</div>
    <div class="panelFields" id="panelFields"></div>`
  bind('[data-pane]',b=>{tab=b.dataset.pane;placeMode=false;inspector();hotspots()})
  const form=$('panelFields')
  if(tab==='style'){
    form.innerHTML=`<section><h3>全局配色 <button id="resetStyle" title="重置全局样式">${icon('reset',15)}</button></h3>
    ${select('palette','',numOpts(Object.keys(config.palettes)),s.palette)}
    <div class="colorStrip">${styled().slice(0,8).map((hex,i)=>`<input type="color" title="自定义第 ${i+1} 色" data-swatch="${i}" value="${hex}">`).join('')}</div>
    ${toggle(s,'alternate','子图依次使用色板颜色')}</section>
    <section><h3>字体与线条</h3>
    ${pick(s,'family','',numOpts(config.families))}
    ${group(field(s,'size','字号 (pt)','min=6 max=20'),field(s,'ticksize','刻度字号','min=5 max=22'))}
    ${group(field(s,'linewidth','线宽 (pt)','min=.3 max=5'),pick(s,'linestyle','线型',{'-':'实线','--':'虚线',':':'点线','-.':'点划线'}))}
    <details><summary>数据点与图例</summary><div class="stack">${group(pick(s,'marker','符号',{'':'默认',o:'圆形',s:'方形','^':'三角',D:'菱形',x:'叉形'}),field(s,'markersize','大小 (pt)'))}
    ${pick(s,'legend_at','图例位置',{best:'自动','upper left':'左上','upper right':'右上','lower left':'左下','lower right':'右下','center right':'右侧'})}
    ${pick(s,'heat','热图色板',numOpts(['RdBu_r','coolwarm','viridis','magma','cividis']))}
    ${toggle(s,'legend','显示多系列图例')}${toggle(s,'labels','显示热图数值与峰位')}</div></details></section>
    <section><h3>坐标轴</h3>${group(select('frame','边框',{false:'开放',true:'四边封框'},String(s.frame)),pick(s,'ticks','刻度方向',{in:'向内',out:'向外',inout:'双向'}))}
    ${group(toggle(s,'minor','次刻度'),toggle(s,'grid','网格线'),toggle(s,'opposing','对侧刻度'),toggle(s,'letters','子图编号'))}
    ${field(s,'axiswidth','轴线宽度 (pt)')}</section>
    <section><h3>整版尺寸</h3>
    ${group(field(s,'width','宽度 (mm)'),field(s,'height','高度 (mm)'))}
    ${[2,6].includes(panels.length)?select('columns','版式',panels.length===2?{1:'2 行 × 1 列',2:'1 行 × 2 列'}:{2:'3 行 × 2 列',3:'2 行 × 3 列'},columns):''}
    ${input('title','整版标题',s.title)}
    ${toggle(s,'transparent','导出透明背景')}</section>`
    $('resetStyle').onclick=()=>{remember();design=initialDesign(panels.length);columns=panels.length===1?1:panels.length===6?3:2;paint()}
    form.onchange=e=>{
      const t=e.target
      if(!t.checkValidity()){t.reportValidity();return}
      remember()
      if(t.dataset.swatch!==undefined){
        design.colors=[...styled()]
        design.colors[+t.dataset.swatch]=t.value
      }else if(t.name==='columns'){
        columns=+t.value
        design.width=columns===1?110:186
        design.height=columns===1?170:panels.length===6?(columns===2?210:145):79
        inspector()
      }else{
        s[t.name]=t.name==='frame'?t.value==='true':fields(form)[t.name]
        if(t.name==='palette'){s.colors=[];inspector()}
      }
      $('undoFlow').disabled=false;$('redoFlow').disabled=true;preview(60)
    }
  }else if(tab==='data'){
    const names=optNames(p.file),kinds={...config.kinds}
    if(!p.file.image)delete kinds.image
    const regular=['line','area','scatter','linear','fit'].includes(p.kind)
    const target=['predict','classify'].includes(p.kind)
    form.innerHTML=`<section><h3>子图 (${letters[selected]})</h3>${select('file','数据源',app.files.map(f=>f.data.name),app.files.indexOf(p.file))}
      ${pick(p,'kind','图形类型',kinds)}${kindHelp[p.kind]?hint(kindHelp[p.kind]):''}
      ${p.file.image?'<button class="outline" id="digitize">从图中提取曲线</button>':''}
      ${panels.length>1?select('swap','交换位置',panels.map((slot,i)=>letters[i]+' · '+slot.file.data.name),selected):''}</section>
      ${p.kind!=='image'?`<section>${pick(p,'x',target?'目标列 X':'X 数据列',names)}
        <b>${target?'特征列 Y':'Y 数据列 · 可多选'}</b>
        <div id="ys">${names.map((name,i)=>i===p.x?'':check('y'+i,esc(name),p.ys.includes(i))).join('')}</div>
        ${['scatter','line','area','bar','linear'].includes(p.kind)?select('error','Y 误差列（±）',{'-1':'不显示',...names},p.error??-1):''}
        ${p.kind==='bar'&&p.file.data.categories.length?toggle(p,'categories','用文本列作分类标签'):''}
        ${p.kind==='hist'?field(p,'bins','分箱数'):''}${p.kind==='cluster'?field(p,'k','簇数 K'):''}
        ${regular&&p.steps.length?toggle(p,'compare','叠加原始首条曲线'):''}
        </section>`:''}
      <section>${input('title','子图标题',p.title)}${p.kind!=='image'?input('xlabel','X 轴名称',p.xlabel)+input('ylabel','Y 轴名称',p.ylabel):''}
      ${regular?pick(p,'scale','坐标刻度',{auto:'自动',linear:'线性',logx:'X 对数',logy:'Y 对数',logxy:'双对数'})+toggle(p,'reverse','反向 X 轴')+
        group(field(p,'xmin','X 下限'),field(p,'xmax','X 上限'),field(p,'ymin','Y 下限'),field(p,'ymax','Y 上限')):''}</section>`
    if($('digitize'))$('digitize').onclick=trace
    form.onchange=async e=>{
      const t=e.target,k=t.name,v=t.value
      try{
        if(k==='x'||t.closest('#ys')){
          const x=+form.querySelector('[name=x]').value
          const ys=names.map((_,i)=>i).filter(i=>i!==x&&form.querySelector(`[name=y${i}]`)?.checked)
          if(!ys.length&&k==='x')ys.push(p.x)
          if(!ys.length||ys.length>16)throw Error('请选择 1–16 个 Y 列')
          await updateSteps(p.steps,{x,ys});return
        }
        remember()
        if(k==='file')panels[selected]=panel(app.files[v])
        else if(k==='swap'){
          panels[selected]=panels[v];panels[v]=p
          selected=+v
        }else if(k==='error')p.error=+v===-1?null:+v
        else p[k]=fields(form)[k]
        paint()
      }catch(err){fail(err);inspector()}
    }
  }else{
    form.innerHTML=`<section><h3>文字框 · 图 (${letters[selected]})</h3>
      <label>文字内容<input id="noteText" name="text" maxlength="120" placeholder="输入样品名、条件或说明"></label>
      ${group(num('size','字号 (pt)',11,'min="5" max="48"'),input('color','文字颜色','#202433','color'))}
      ${group(check('bold','加粗',true),check('box','文字边框',false))}
      ${num('angle','旋转角度 (°)',0,'min="-180" max="180"')}
      ${group(num('x','水平 (%)',50),num('y','垂直 (%)',85))}
      <button id="place" class="primary">${icon('target',16)}点击画布放置</button>
      <button id="exact" class="outline">按百分比放置</button>
      ${hint('以轴框左下角为原点。添加后可直接拖动图中文字，或点下方列表修改。')}</section>
      <section><h3>已有标注 · ${p.notes.length}</h3>
      ${p.notes.map((n,i)=>`<div class="row"><button class="noteEdit" data-edit="${i}">${icon('edit',14)}<span class="truncate">${esc(n.text)}</span></button>
      <button class="danger" data-delete-note="${i}" title="删除标注">${icon('trash',15)}</button></div>`).join('')}</section>`
    $('place').onclick=()=>{
      if(!noteDraft())return
      placeMode=!placeMode
      $('place').textContent=placeMode?'取消放置':'点击画布放置'
      if(placeMode){tell('请在图内点击要放置文字的位置');$('paper').scrollIntoView({block:'nearest'})}
      hotspots()
    }
    $('exact').onclick=()=>{
      const n=noteDraft();if(!n)return
      remember();p.notes.push(n);placeMode=false;paint()
    }
    bind('[data-edit]',b=>{
      const i=+b.dataset.edit,n=p.notes[i]
      for(const [key,value] of Object.entries(n)){
        const t=form.querySelector('[name='+key+']')
        if(t.type==='checkbox')t.checked=value
        else t.value=['x','y'].includes(key)?+(value*100).toFixed(2):value
      }
      $('exact').textContent='保存修改'
      $('exact').onclick=()=>{
        const note=noteDraft()
        if(note){remember();p.notes[i]=note;paint()}
      }
    })
    bind('[data-delete-note]',b=>{remember();p.notes.splice(+b.dataset.deleteNote,1);paint()})
  }
}
function noteDraft(){
  const n=fields($('panelFields'))
  if(!n.text.trim()){tell('请先输入标注文字',true);return}
  if(n.x<0||n.x>100||n.y<0||n.y>100||n.size<5||n.size>48||Math.abs(n.angle)>180){tell('请核对位置、字号和旋转角度',true);return}
  return {...n,x:n.x/100,y:n.y/100}
}
function showBottom(){
  const p=here(),out=p.output,d=result(p)
  const reports=out?.reports||[]
  let html='',headers=[],rows=[]
  if(bottom==='data'){
    headers=d.categories?.length?['标签',...d.columns]:d.columns
    rows=d.rows.slice(0,100).map((r,i)=>d.categories?.length?[d.categories[i],...r]:r)
    html=`<div class="hint">${number(d.rows.length)} 行 · ${d.columns.length} 个数值列 · 显示前 100 行${p.steps.length?' · 已处理，列名沿用原表，请核对变换后单位':''}</div>`
  }else if(bottom==='stats'){
    headers=['数据列','有效','缺失','均值','标准差','最小值','中位数','最大值','IQR 离群']
    rows=(out?.stats||[]).map(r=>[r.name,r.count,r.missing,r.mean,r.std,r.minimum,r.median,r.maximum,r.outliers])
  }else{
    html=reports.length?reports.map(r=>`<div class="report"><b>${r.step}. ${r.label} · ${esc(summary(p.steps[r.step-1]))}</b>　${r.input} → ${r.output} 行
       ${hint(details[r.op])}
       ${r.metrics.map(m=>`<strong>${esc(m.column)}</strong><div class="metrics">
       <span>估计噪声降低<b>${fmt(m.rate,2)}%</b></span><span>噪声 σ（原 Y 单位）<b>${fmt(m.before,3)} → ${fmt(m.after,3)}</b></span>
       <span>估计 SNR (dB)<b>${fmt(m.snr_in,2)} → ${fmt(m.snr_out,2)}</b></span>
       <span>改动 RMS<b>${fmt(m.rmse,3)}</b></span></div>
       ${hint('σ̂ = MAD(Δ²y) / (0.67449 × √6)，降低率 = (1 − σ̂后 / σ̂前) × 100%。基于白噪声假设，可能包含真实高频结构。')}</div>`).join('')}</div>`).join(''):hint('添加处理步骤后，这里将列出算法、参数和处理前后的差异。')
    html+='<button id="principles" class="text-action">查看公式、单位与假设</button>'
  }
  const notes=[...p.file.notices,...(out?.warnings||[])]
  const formatCell=v=>typeof v==='number'?Number(v.toPrecision(7)):v??'—'
  $('insights').innerHTML=`<div class="tablehead"><div class="tabs">${[['data','数据预览'],['stats','统计概览'],['report','处理报告']].map(([k,l])=>`<button data-result="${k}" class="${k===bottom?'active':''}">${l}</button>`).join('')}</div>
    <button id="saveTable">${icon('download',15)}${bottom==='report'?'JSON':'CSV'}</button></div>
    <div class="reportBody">${notes.map(warn).join('')}${html}</div>
    ${headers.length?`<div class="scroll"><table><thead><tr>${headers.map(v=>'<th>'+esc(v)+'</th>').join('')}</tr></thead><tbody>
    ${rows.map(row=>'<tr>'+row.map(v=>'<td>'+esc(formatCell(v))+'</td>').join('')+'</tr>').join('')}</tbody></table></div>`:''}`
  bind('[data-result]',b=>{bottom=b.dataset.result;showBottom()})
  if($('principles'))$('principles').onclick=app.guide
  $('saveTable').onclick=()=>{
    if(bottom==='report')return save('PeakLab_report.json',JSON.stringify({source:d.name,x:p.x,ys:p.ys,steps:p.steps,reports,notes},null,2))
    csv(d.name+'_'+bottom,[headers,...(bottom==='stats'?rows:d.categories?.length?d.rows.map((r,i)=>[d.categories[i],...r]):d.rows)])
  }
}
function exportPlate(){
  const s=design
  modal('导出图形',`<div class="stack"><button type="button" class="primary" id="paperTransfer">送到论文 ↗</button><img class="exportProof" src="${$('proof').src}" alt="整版预览">
    ${group(select('format','格式',{svg:'SVG · 矢量',pdf:'PDF · 矢量',png:'PNG · 位图'},format),select('dpi','分辨率',numOpts([300,600,1200]),s.dpi))}
    ${hint(`${panels.length} 幅图 · ${s.width} × ${s.height} mm · 统一排版，图片保留栅格形式。`)}</div>`,actions('下载图形'),'medium')
  $('paperTransfer').onclick=()=>{
    const payload={plate:plate(),sources:panels.map(p=>p.file.original||{name:p.file.data.name,sha256:'未提供'})}
    const receiver=window.open('/static/research.html#transfer','_blank')
    if(!receiver)return tell('请允许本机页面打开新窗口')
    const onReady=e=>{
      if(e.origin!==location.origin||e.source!==receiver||e.data!=='peaklab-ready')return
      window.removeEventListener('message',onReady)
      receiver.postMessage({type:'peaklab-plate',payload},location.origin)
    }
    window.addEventListener('message',onReady)
    setTimeout(()=>window.removeEventListener('message',onReady),60000)
  }
  $('back').onclick=close
  const btn=$('ok')
  btn.onclick=async()=>{
    const f=fields($('modal'));format=f.format;s.dpi=+f.dpi
    btn.disabled=true;btn.textContent='正在生成…'
    try{
      const blob=await request('plate',plate(format),true)
      save('PeakLab_'+panels.length+'panel.'+format,blob);close()
    }catch(e){fail(e)}
    finally{btn.disabled=false;btn.textContent='下载图形'}
  }
}

function showAssistant(){
  const p=here(),form=$('assistant')
  const examples=p.file.image?['在左上角标注“样品 A”','四图排版，使用 Science 配色','四边封框']:
    [p.file.settings.kind==='XY'?'画散点图，做线性回归':'用 11 点 2 阶平滑去噪','归一化后画折线图','四边封框，刻度向内']
  form.innerHTML=`<div class="assistHead"><h3>${icon('magic',18)}绘图助手</h3>
    ${config.local_model?check('model','本机模型',model):'<small>离线指令</small>'}
    <button id="assistHelp">${icon('info',15)}指令示例</button></div>
    ${message?`<p class="reply">${esc(message)}</p>`:''}
    <form id="prompt"><input required maxlength="500" aria-label="绘图助手指令" placeholder="描述你想做的操作，例如，先去噪，再归一化…" value="${esc(command)}"><button aria-label="发送指令">${icon('send',18)}</button></form>
    <div class="suggestions">${examples.map(e=>`<button data-example="${e}">${e}</button>`).join('')}</div>`
  const prompt=$('prompt'),text=prompt.querySelector('input')
  const advise=document.createElement('button')
  advise.className='text-action';advise.textContent='分析建议'
  advise.onclick=()=>{message=advice(p);showAssistant()}
  $('assistHelp').before(advise)
  text.oninput=()=>command=text.value
  if(config.local_model)form.querySelector('[name=model]').onchange=e=>model=e.target.checked
  bind('[data-example]',b=>{command=text.value=b.dataset.example;prompt.requestSubmit()})
  $('assistHelp').onclick=()=>modal('绘图助手 · 可用指令',`<div class="stack">${hint('离线模式会匹配常用短句。用逗号分隔操作，先预览识别到的步骤，再确认执行。未列出的内容不会执行。')}
    ${['先截取 25 到 80 的范围，再用 11 点 2 阶平滑，然后归一化','扣除基线，再画折线图','FFT 低通 20%，再求导','y = (y - mean(y)) / std(y)','第1列作为X，第2列作为Y，画散点图，做线性回归','使用 Nature 配色，四图排版，四边封框，刻度向内','在右上角标注“GaN (002)”','画相关热图','做 PCA','K-means 聚类'].map(e=>`<button class="example" data-command="${esc(e)}">${esc(e)}</button>`).join('')}
    ${hint('可在本机配置 Ollama 扩展指令理解，启用后只传递指令文本，不发送表格或图像。')}</div>`)
  $('assistHelp').addEventListener('click',()=>bind('[data-command]',b=>{text.value=command=b.dataset.command;close();text.focus()}))
  prompt.onsubmit=async e=>{
    e.preventDefault()
    const b=prompt.querySelector('button')
    b.disabled=true
    try{
      if(/推荐|建议|为什么|怎么|原理|如何|信噪比|降噪率|去噪率|snr|rate/i.test(text.value)&&!model){
        message=advice(p)
        command='';showAssistant();return
      }
      const plan=await request('plan',{text:text.value,use_model:model})
      if(here()===p)confirmPlan(plan,text.value)
    }catch(err){fail(err)}
    finally{b.disabled=false}
  }
}
function confirmPlan(plan,text){
  const p=here(),items=[]
  if(plan.x!=null||plan.y!=null)items.push('数据列 · X '+((plan.x??p.x)+1)+'，Y '+((plan.y??p.ys[0])+1))
  plan.steps.forEach(s=>items.push(config.ops[s.op]+' '+summary(s)))
  if(plan.kind)items.push('图形 · '+config.kinds[plan.kind])
  if(plan.palette)items.push('配色 · '+plan.palette)
  if(plan.frame!=null)items.push(plan.frame?'四边封框':'仅保留左、下轴线')
  if(plan.ticks)items.push('刻度 · '+({in:'向内',out:'向外',inout:'双向'})[plan.ticks])
  if(plan.grid!=null)items.push(plan.grid?'显示网格':'隐藏网格')
  if(plan.layout)items.push('排版 · '+plan.layout+' 幅图')
  if(plan.note)items.push('文字 · '+plan.note+'（'+(plan.place||'中间')+'）')
  if(plan.size)items.push('字号 · '+plan.size+' pt')
  if(plan.linewidth)items.push('线宽 · '+plan.linewidth+' pt')
  if(!items.length){message=plan.message||'未识别该操作，请尝试指令示例。';showAssistant();return}
  modal('确认操作',`<div class="stack"><p>${esc(text)}</p>${items.map((item,i)=>`<div class="row"><span class="index">${i+1}</span>${esc(item)}</div>`).join('')}
    ${hint('只执行以上操作。数据处理针对当前子图，样式同步全版。执行后可以撤销。')}</div>`,actions('执行'))
  $('back').onclick=close
  $('ok').onclick=safe(async()=>{
    const btn=$('ok');btn.disabled=true
    try{
      const next=clonePanel(p)
      if(plan.x!=null)next.x=plan.x
      if(plan.y!=null)next.ys=[plan.y]
      next.steps.push(...plan.steps)
      await compute(next)
      if(plan.kind)next.kind=plan.kind
      else if(plan.steps.length&&next.kind==='image')next.kind='line'
      const filters=['sg','median','mean','gauss','fft']
      if(plan.steps.length)next.compare=next.steps.every(s=>filters.includes(s.op))
      if(plan.note){
        const [x,y]=({'左上':[.16,.89],'左下':[.16,.12],'右上':[.84,.89],'右下':[.84,.12]})[plan.place]||[.5,.5]
        next.notes.push({x,y,text:plan.note,size:10,bold:true,color:'#202433',angle:0,box:false})
      }
      remember();panels[selected]=next
      for(const key of ['frame','ticks','palette','size','linewidth','grid'])if(plan[key]!=null)design[key]=plan[key]
      if(plan.palette)design.colors=[]
      if(plan.layout && plan.layout!==panels.length)resizeLayout(plan.layout,app.files.filter(f=>f.sample===source().sample))
      const m=next.output.reports.flatMap(r=>r.metrics).at(-1)
      message='已应用 '+items.join(' → ')+(m&&plan.steps.length?'。末次滤波的估计噪声降低 '+fmt(m.rate,1)+'%，详见处理报告。':'')
      bottom=plan.steps.length?'report':'data'
      command=''
      close();paint()
    }finally{btn.disabled=false}
  })
}
function recipe(){
  const {file,output,...spec}=here()
  return {version:2,design,spec}
}
export function studioPreset(){
  const key='PeakLab.studio.v2'
  const saved=JSON.parse(localStorage.getItem(key)||'[]')
  modal('工作流方案',`<div class="stack">${hint('保存当前子图的列选择、处理步骤、标注和整版样式，不含实验数据。可复用到其他相同结构的数据表。')}
  ${input('name','方案名称',config.kinds[here().kind]+' · '+design.palette,'text','maxlength=80')}
  <button id="store" class="primary">保存到浏览器</button>${group('<button id="saveJSON" class="outline">导出 JSON</button>','<button id="readJSON" class="outline">导入 JSON</button>')}
  <input id="loadJSON" type="file" hidden accept=".json">
  ${saved.map((s,i)=>`<div class="row"><strong class="truncate">${esc(s.name)}</strong><button class="text-action" style="margin-left:auto" data-load-plan="${i}">应用</button><button class="danger" data-del-plan="${i}">${icon('trash',15)}</button></div>`).join('')}</div>`)
  function persist(){localStorage.setItem(key,JSON.stringify(saved));studioPreset()}
  $('store').onclick=safe(()=>{saved.push({name:fields($('modal')).name,...recipe()});persist()})
  $('saveJSON').onclick=()=>save('PeakLab_flow.json',JSON.stringify(recipe(),null,2))
  $('readJSON').onclick=()=>$('loadJSON').click()
  async function apply({version,design:s,spec}){
    if(version!==2||!s||!spec)throw Error('请选择可视化工作台的工作流方案文件')
    const checked=await request('verify-flow',{design:s,panel:{...spec,compare:null,data:source().data}})
    const next={...panel(source()),...checked.panel,compare:!!spec.compare}
    await compute(next)
    const old=snapshot()
    try{
      panels[selected]=next;design=checked.design
      if(!Array.isArray(next.notes)||!Array.isArray(next.steps))throw Error('工作流字段有误')
      await request('plate?vector=1',plate())
      undo.push(old);redo.length=0
      close();paint()
    }catch(e){restore(old);throw e}
  }
  $('loadJSON').onchange=safe(async e=>apply(JSON.parse(await e.target.files[0].text())))
  bind('[data-load-plan]',safe(b=>apply(saved[+b.dataset.loadPlan])))
  bind('[data-del-plan]',b=>{saved.splice(+b.dataset.delPlan,1);persist()})
}

function advice(p){
  if(p.file.image&&p.kind==='image')return '这张图片可以直接组图。提取曲线时请在图片上标定左下、右上角，选取曲线颜色，核对红色覆盖线和坐标范围。'
  const stats=p.output?.stats||[],y=stats[p.ys[0]],x=stats[p.x]
  if(!x||!y)return '正在读取数据，请稍后查看统计概览。'
  const m=p.output.reports.flatMap(r=>r.metrics).at(-1)
  if(m)return `最近一次滤波，${m.column} 的高频噪声估计从 ${fmt(m.before,4)} 降至 ${fmt(m.after,4)}，估计降低率 ${fmt(m.rate,1)}%，估计信噪比 ${fmt(m.snr_in,2)} → ${fmt(m.snr_out,2)} dB。用二阶差分的中位绝对偏差估算，不能证明真实峰完全保留。请到处理报告核对原理，并比较峰高与 FWHM。`
  if(x.missing||y.missing)return `当前 X 列缺失 ${x.missing} 项，首个 Y 列缺失 ${y.missing} 项。${x.missing?'先去除缺失行，再检查采样间隔。':'如果 X 单调，可尝试线性填补 Y。'}`
  if(!y.std)return '首个 Y 列为常量，无法归一化、求 Pearson 系数或做有效回归。请更换数据列。'
  if(p.file.settings.kind==='XRR')return '先检查横轴是 θ、2θ 还是 qz。建议选择临界角以上的连续条纹，使用对数纵轴。过宽的平滑窗口会改变条纹间距。'
  if(y.count<100||p.kind==='scatter')return `共 ${y.count} 个观测值，首个 Y 列有 ${y.outliers} 个 IQR 候选离群点。可先画散点图检查分布，再做线性回归。多列测量可勾选更多 Y，使用 PCA 查看样本分布。`
  return `首个 Y 列有 ${y.count} 个值。建议用 ${y.count>1000?11:5} 点 2 阶 Savitzky–Golay 滤波，观察峰形是否保留。IQR 标出的 ${y.outliers} 个离群值可能是真实峰。执行后将报告估计噪声降低率及 SNR。`
}
