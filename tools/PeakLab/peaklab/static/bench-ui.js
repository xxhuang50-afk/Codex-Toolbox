// Local quick plotting. The editor owns project snapshots and draft storage.
import {chart,esc} from './charts.js'
import {zipSync,strToU8} from './bench-zip.js'
const domains={XY:'通用 XY',XRD:'XRD 衍射',XRR:'XRR 反射',RC:'摇摆曲线',Raman:'Raman',XPS:'XPS',NMR:'NMR',FMR:'FMR',UV:'UV-Vis',FTIR:'FTIR',PL:'光致发光',IV:'I–V',CV:'C–V',Hall:'Hall',Temp:'变温',Time:'时间序列',Life:'寿命数据'}
const groups={
 '常用':{log:'对数 Y 轴',line:'线性坐标',max:'最大值归一',asls:'自动扣背景',sg:'平滑',fit:'拟合与残差',regress:'线性回归',repeat:'平均值 ± SD'},
 '变换':{log10:'log₁₀',ln:'自然对数 ln',log2:'log₂',exp:'e 的幂',pow10:'10 的幂',square:'平方',cube:'立方',sqrt:'平方根',inverse:'倒数',negative:'取负',abs:'绝对值',power:'指定次方',plus:'加',minus:'减',times:'乘',divide:'除'},
 '归一化':{max:'除以最大值',minmax:'缩放至 0–1',pct:'峰高百分比',area:'积分面积归一',l2:'L2 范数',z:'Z 分数',peak:'绝对峰值归一',ref:'除以参考值',zero:'首点归零'},
 '平滑与背景':{sg:'SG 平滑',mean:'滑动平均',gauss:'高斯滤波',median:'中值滤波',anomaly:'标出异常候选',asls:'AsLS 扣背景',linear:'扣端点连线',poly:'扣二次背景',snip:'SNIP 扣背景',shirley:'Shirley 扣背景',blank:'扣空白 / 暗电流'},
 '曲线与批量':{deriv:'一阶导数',deriv2:'二阶导数',integral:'累积积分',interp:'等距重采样',cubic:'三次样条',crop:'截取 X 区间',sort:'按 X 升序',reverse:'反转行序',flip:'反转横轴显示',stack:'堆叠',multi:'共享 X 子图',align:'主峰移至指定 X',alignall:'对齐到首条主峰',repeat:'平均值 ± SD',diff:'曲线差',ratio:'曲线比'},
 'XRD':{log:'对数 Y 轴',max:'强度归一',stack:'堆叠比较',asls:'自动扣背景',peaks:'自动标峰',fit:'拟合与残差',reflection:'晶面间距 / 晶粒',theta:'2θ → θ',twotheta:'θ → 2θ',d:'2θ → d',q:'2θ → Q',fromd:'d → 2θ',fromq:'Q → 2θ'},
 '光学与电学':{energy:'波长 nm → eV',absorb:'T (%) → 吸光度',trans:'吸光度 → T (%)',direct:'Tauc 直接跃迁',indirect:'Tauc 间接跃迁',current:'电流密度 J',resistance:'静态电阻 V/I',conductance:'电导 I/V',invT:'1000/T (K)',arrhenius:'Arrhenius 图',weibull:'Weibull 概率图'},
 '图形与标注':{log:'对数 Y 轴',logx:'对数 X 轴',logxy:'双对数',line:'线性坐标',flip:'反转横轴显示',refline:'定值虚线',band:'区间着色',cut:'横轴断轴',inset:'局部放大',offset:'堆叠间距',reset:'重置视图'}
}
const labels=Object.assign({},...Object.values(groups))
const choices={XRD:'log max asls fit',XRR:'log q max peaks',RC:'max linear fit',Raman:'asls sg max fit',XPS:'flip shirley fit',NMR:'flip integral peaks',FMR:'linear deriv fit',UV:'energy absorb trans',FTIR:'flip asls peaks',PL:'energy max fit',IV:'abs current resistance',CV:'deriv max integral',Hall:'regress zero',Temp:'invT arrhenius',Time:'zero mean integral',Life:'weibull log',XY:'log max sg regress'}
const effects={d:'d (Å)',q:'Q (Å⁻¹)',theta:'θ (°)',twotheta:'2θ (°)',fromd:'2θ (°)',fromq:'2θ (°)',energy:'光子能量 (eV)',invT:'1000/T (K⁻¹)',current:'J (A/cm²)',resistance:'R (Ω)',conductance:'G (S)',direct:'(αhν)²',indirect:'(αhν)½',absorb:'吸光度',trans:'T (%)',pct:'相对强度 (%)'}
const xops=['d','q','fromq','fromd','theta','twotheta','energy','invT'],spectral=['d','q','fromd','fromq','reflection']
const axes=['log','logx','logxy','line','stack','multi'],filters=['mean','sg','median','gauss','snip','asls']
const custom=['power','plus','minus','times','divide','ref','align','current','offset'],two=['diff','ratio','blank']
const charts=['refline','band','cut','inset'],span=['crop','band','cut','inset']
const split=(s,n)=>Array.from({length:Math.max(1,Math.ceil(s.length/n))},(_,i)=>s.slice(i*n,(i+1)*n))
const fmt=v=>v==null?'—':Number.isFinite(v)?+v.toPrecision(7):v
const names=t=>Object.fromEntries(t.columns.map((n,i)=>[i,n]))
const clone=structuredClone
const safe=c=>typeof c==='string'?'"'+(/^\s*[=+@-]/.test(c)?"'":'')+c.replaceAll('"','""')+'"':c??''
const csv=rows=>'\uFEFF'+rows.map(r=>r.map(safe).join(',')).join('\r\n')
const plain=v=>new Blob([v],{type:'text/csv;charset=utf-8'})
function unique(t,key){
 let name=key.slice(0,230),i=1
 while(t.columns.includes(name))name=key.slice(0,230)+' · '+(++i)
 return name
}
function align(items){
 const ts=items.map(({data:t,info:{x}})=>{
  const rows=t.rows.slice()
  if(rows[0][x]>rows.at(-1)[x])rows.reverse()
  if(rows.some((r,i)=>r[x]==null||i&&r[x]<=rows[i-1][x]))throw Error('公共区间需要 X 单调且无重复或缺失')
  return {rows,x}
 })
 const lo=Math.max(...ts.map(a=>a.rows[0][a.x])),hi=Math.min(...ts.map(a=>a.rows.at(-1)[a.x]))
 const grid=ts[0].rows.map(r=>r[ts[0].x]).filter(x=>x>=lo&&x<=hi)
 if(grid.length<2)throw Error('重叠区间不足两个点，请分开导入')
 return items.map((item,i)=>{
  const {rows,x}=ts[i]
  let j=0
  return {...item,data:{...item.data,categories:[],rows:grid.map(a=>{
   while(j+1<rows.length&&rows[j+1][x]<a)j++
   const l=rows[j],r=rows[j+1],p=(a-l[x])/(r[x]-l[x])
   return l.map((v,k)=>k===x?a:p===0?v:p===1?r[k]:v==null||r[k]==null?null:v+(r[k]-v)*p)
  })}}
 })
}
function join(items){
 const q=items[0],table=clone(q.data),x=q.info.x
 const order=a=>[a.info.y,...a.data.columns.map((_,i)=>i).filter(i=>i!==a.info.x&&i!==a.info.y)]
 let ys=order(q)
 if(items.length>1){
  const label=(item,n)=>item.data.name.replace(/\.[a-z0-9]+$/i,'')+' · '+n
  table.columns=table.columns.map((n,i)=>i===x?n:label(q,n).slice(0,235))
  for(let item of items.slice(1)){
   const t=item.data
   if(t.rows.length!==table.rows.length||t.rows.some((r,i)=>r[item.info.x]!==table.rows[i][x]))return null
   for(let j of order(item)){
    if(table.columns.length>=64)throw Error('合并超过 64 列，请分批打开')
    ys.push(table.columns.length)
    table.columns.push(unique(table,label(item,t.columns[j])))
    table.rows.forEach((row,i)=>row.push(t.rows[i][j]))
   }
  }
 }
 if(q.info.domain==='XRD')ys=ys.filter(j=>!/(^| · )((序号|编号|index|no\.?|point|step)\s*$|sigma|error|时间|time)/i.test(table.columns[j]))
 if(!ys.length)ys=[q.info.y]
 return {table,x,ys:ys.slice(0,16),total:ys.length}
}
export function createBench(ctx){
 const {$,A,D,F,btn,inp,sel,row,chips,check,dialog,on,change,guard,act,reset,initial,post,say,download,hash,draft,analyze,draw,point,saveBefore,render,remember,grid}=ctx
 let s,busy=false,pan=null,token=0
 function init(v){s=v;$('shortcuts').hidden=v.mode!=='plot'||!v.table}
 const clock=()=>new Date().toISOString()
 const source=()=>s.rawTables?.length?s.rawTables:[s.table]
 const domain=()=>s.domain||s.settings?.kind||'XY'
 const series=()=>s.ys.includes(ctx.series())?ctx.series():s.ys[0]
 const view=()=>{for(let a of ['xmin','xmax','ymin','ymax'])delete s[a];delete s.cut}
 const invalidate=()=>{s.fit=null;delete s.reflection;if(s.type==='fit')s.type='line'}
 const original=()=>{if(!s.original)s.original={table:clone(s.table),x:s.x,ys:[...s.ys],settings:clone(s.settings)}}
 const mark=()=>{original();invalidate();s.steps.push({method:'edit',label:'编辑工作表',time:clock()})}
 const track=(method,label,params={},notes=[],before=null)=>s.steps.push({method,label,params,notes,time:clock(),before})
 function restore(){
  if(!s.original)return
  act(()=>{
   Object.assign(s,clone(s.original));s.styles={};s.steps=[];s.type='line';s.flipX=false
   delete s.xlabel;delete s.ylabel;delete s.inset;s.refs=[];invalidate();view();ctx.pick(s.ys[0])
  },'已恢复导入时的工作表，原文件保持不变')
  D.close()
 }
 async function receive(files){
  const ticket=++token,list=[],warn=[]
  if(files.length>64)throw Error('一次最多处理 64 个文件')
  for(let f of files){
   try{
    const a=await post('bench/import?name='+encodeURIComponent(f.name),f),digest=await hash(f)
    a.files.forEach(item=>{list.push({...item,hash:digest});warn.push(...item.notices.map(n=>f.name+' · '+n))})
    warn.push(...a.warnings)
   }catch(e){warn.push(f.name+' · '+e.message)}
  }
  if(ticket!==token)return
  if(!list.length)throw Error(warn.join(' ')||'未发现可读数据')
  if(list.length>64)throw Error('请每批选择不超过 64 张表')
  async function finish(data,interpolated=false,items=list){
   const q=initial('plot'),one=items[0]
   q.table=data.table;q.x=data.x;q.ys=data.ys;q.settings=one.settings;q.domain=one.info.domain
   q.rawTables=items.map(i=>i.data);q.source=items.map(i=>({hash:i.hash,name:i.data.name,info:i.info}))
   q.notices=[...warn]
   if(data.total>16)q.notices.push('先显示前 16 条，可在右侧勾选其他列')
   if(interpolated)q.notices.push('已确认按首表公共区间线性插值，原始各表保存在工程及 Excel 中')
   q.original={table:clone(q.table),x:q.x,ys:q.ys.slice(),settings:clone(q.settings)}
   if(items.length>1)q.title=(domains[q.domain]||'曲线')+' · '+items.length+' 组对比'
   q.wave=q.source.every(a=>a.info.wave===one.info.wave)?one.info.wave:null
   if(s.table||s.layers.length)await draft(s.mode,s)
   if(ticket!==token)return
   D.close();reset(q)
   say(q.table.rows.length+' 行 · '+q.ys.length+' 条曲线 · X 为 '+q.table.columns[q.x]+'。'+(q.notices[0]||'滚轮缩放，拖动画布平移，Shift 框选。'),!!q.notices.length)
  }
  const packed=join(list)
  if(packed)return finish(packed)
  dialog('横坐标不同','<p>在公共区间按首表 X 线性插值。仅在各表横轴物理量和单位一致时使用，不外推。</p><div class="scroll">'+list.map(i=>'<p>'+esc(i.data.name)+'　'+esc(i.data.columns[i.info.x])+' · '+i.data.rows.length+' 行</p>').join('')+'</div>'+chips(btn('common','按公共区间合并'),btn('single','只打开首表')))
  on('common',()=>finish(join(align(list)),true));on('single',()=>finish(join([list[0]]),false,[list[0]]))
 }
 async function drop(d){
  const entries=[...d.items].map(i=>i.webkitGetAsEntry?.()).filter(Boolean)
  if(!entries.some(e=>e.isDirectory))return [...d.files]
  const files=[]
  async function walk(e){
   if(e.isDirectory){
    const rd=e.createReader()
    for(;;){const xs=await new Promise((yes,no)=>rd.readEntries(yes,no));if(!xs.length)break;for(let x of xs)await walk(x)}
   }else if(/\.(csv|tsv|txt|dat|xy|xye|asc|prn|xlsx?|xlsm|xrdml|ras|uxd|dx|jdx)$/i.test(e.name))files.push(await new Promise((yes,no)=>e.file(yes,no)))
   if(files.length>64)throw Error('文件夹内数据过多，请分批拖入，最多 64 个文件')
  }
  for(let e of entries)await walk(e)
  if(!files.length)throw Error('文件夹中没有可识别的表格或谱线')
  return files.sort((a,b)=>a.name.localeCompare(b.name,undefined,{numeric:true}))
 }

 function shortcuts(){
  if(!s.table||s.mode!=='plot')return
  const items=(choices[domain()]||choices.XY).split(' ')
  if(s.ys.length>1)items.splice(2,0,'stack')
  if(s.type==='log'&&items[0]==='log')items[0]='line'
  const misses=mask(s.type),warnings=s.notices?.length
  $('shortcuts').innerHTML='<select aria-label="数据类型" id="domain">'+Object.entries(domains).map(([k,v])=>'<option value="'+k+'" '+(k===domain()?'selected':'')+'>'+v+'</option>').join('')+'</select>'+items.map(k=>btn('do-'+k,({log:'Y 轴对数',line:'恢复线性',asls:'扣背景',max:'归一化',sg:'平滑',stack:'堆叠',fit:'自动拟合'})[k]||labels[k])).join('')+'<i></i>'+(misses?'<span class="warn">对数留空 '+misses+' 点</span>':'')+btn('inspect',warnings?'导入提示 '+warnings:'核对数据')+btn('history','处理记录 '+s.steps.length)+btn('original','还原数据')+btn('resetView','视图复位')
  change('domain',k=>act(()=>{s.domain=k;invalidate()},'已切换推荐操作。未改变数据。'))
  for(let k of items)on('do-'+k,()=>run(k))
  on('inspect',preview);on('history',historyPanel);on('original',restore);on('resetView',()=>run('reset'))
  $('original').disabled=!s.original
 }
 function preview(){
  const t=s.table
  dialog('核对导入与选列','<p>'+esc(t.name)+' · '+t.rows.length+' 行 · '+t.columns.length+' 列</p>'+
   (s.notices||[]).map(n=>'<p class="warn">'+esc(n)+'</p>').join('')+
   (s.source||[]).map(a=>'<div class="sub">'+esc(a.name)+'　'+esc(a.info?.encoding||'工作表 / 仪器')+'　'+(a.info?.start?'第 '+esc(a.info.start)+' 行起':'')+(a.info?.descending?' · 降序':'')+'</div>').join('')+
   row(sel('previewX','横轴',names(t),s.x),sel('previewY','纵轴',{all:'显示所有其他列',...names(t)},s.ys.length===1?s.ys[0]:'all'))+
   '<div class="scroll"><table><tr>'+t.columns.map(n=>'<th>'+esc(n)+'</th>').join('')+'</tr>'+t.rows.slice(0,6).map(r=>'<tr>'+r.map(v=>'<td>'+esc(v??'—')+'</td>').join('')+'</tr>').join('')+'</table></div>'+chips(btn('useCols','按以上选列绘图'),btn('editGrid','打开数据表')),true)
  on('editGrid',grid)
  on('useCols',()=>{
   const x=+$('previewX').value,y=$('previewY').value
   if(y!=='all'&&+y===x)throw Error('请选择不同的横纵轴')
   act(()=>{s.x=x;s.ys=y==='all'?t.columns.map((_,i)=>i).filter(i=>i!==x):[+y];ctx.pick(s.ys[0]);invalidate();view();delete s.xlabel;delete s.ylabel;s.type='line'})
   D.close()
  })
 }
 function mask(type){
  if(!['log','logx','logxy'].includes(type))return 0
  let n=0
  for(let r of s.table.rows)for(let k of s.ys)if(r[s.x]!=null&&r[k]!=null&&(type!=='log'&&r[s.x]<=0||type!=='logx'&&r[k]<=0))n++
  return n
 }
 function confirmMask(count,go){
  dialog('有 '+count+' 个点不能计算','<p>非正数不能取对数，缺失或超出定义域的结果也没有有效数值。保留原列，结果在这些位置留空，图中不跨过空值连线。</p>'+chips(btn('keepGaps','保留原值，结果留空'),btn('abort','取消')))
  on('keepGaps',go);on('abort',()=>{D.close();render()})
 }
 function chooseAxis(type,confirmed=false){
  const missing=mask(type)
  if(missing&&!confirmed)return confirmMask(missing,()=>chooseAxis(type,true))
  for(let k of s.ys)if(!s.table.rows.some(r=>r[s.x]!=null&&r[k]!=null&&(type!=='logx'&&type!=='logxy'||r[s.x]>0)&&(type!=='log'&&type!=='logxy'||r[k]>0)))throw Error('当前有曲线没有可显示的点，请换列或使用线性坐标')
  D.close()
  act(()=>{s.type=type;view();track('axis',labels[type],{type,missing})},labels[type]+' · 只改变显示，表格数值保持不变'+(missing?' · 留空 '+missing+' 个点':''))
 }
 function menu(group='常用'){
  const dict=groups[group]
  dialog('数据处理','<div class="benchTabs">'+Object.keys(groups).map((n,i)=>'<button id="tab'+i+'" class="'+(n===group?'on':'')+'">'+n+'</button>').join('')+'</div>'+
   '<div class="benchChoices">'+Object.entries(dict).map(([k,v])=>btn('op-'+k,v)).join('')+'</div>'+
   '<p class="sub">当前 '+s.ys.length+' 条曲线。默认一起处理，拟合只分析右侧选中的曲线。数值变换生成新列，原始文件保持不变。</p>'+
   chips(btn('templates','处理预设'),btn('trail','查看记录'),btn('compare','原图对比')),true)
  Object.keys(groups).forEach((n,i)=>on('tab'+i,()=>menu(n)))
  for(let k in dict)on('op-'+k,()=>run(k))
  on('templates',presets);on('trail',historyPanel);on('compare',compare)
 }
 const waveBox=()=>sel('wave','X 射线波长（Å）',{'':'选择射线',...(s.wave?{[s.wave]:'已记录 '+s.wave+' Å'}:{}),'1.5406':'Cu Kα₁ · 1.5406','1.78901':'Co Kα₁ · 1.78901','0.7093':'Mo Kα₁ · 0.7093','1.93604':'Fe Kα₁ · 1.93604',manual:'其他波长'},s.wave||'')+'<div id="otherWave" hidden>'+inp('lambda','波长（Å）','','number','step="any"')+'</div>'
 function options(k){
  const t=s.table,at=series(),one=Object.hasOwn(groups['变换'],k),fit=s.fit?.peaks?.filter(p=>p.fwhm>0)||[]
  const values=t.rows.map(r=>r[s.x]).filter(Number.isFinite),lo=values.reduce((a,v)=>Math.min(a,v),Infinity),hi=values.reduce((a,v)=>Math.max(a,v),-Infinity)
  const hints={reflection:'仅适用于 2θ（度）拟合峰。以高斯近似扣除仪器展宽，K 默认 0.9。展宽填 0 表示未校正。结果为相干衍射域尺寸估算，未分离应变。',d:'横轴必须是 2θ（度）',q:'横轴必须是 2θ（度）',fromd:'横轴须为 d（Å）',fromq:'横轴须为 Q（Å⁻¹）',direct:'X 为光子能量 eV，Y 为吸收系数 α。作图不自动推断带隙。',indirect:'X 为光子能量 eV，Y 为吸收系数 α。作图不自动推断带隙。',weibull:'请选择一列未删失的正寿命数据。按中位秩近似作图。',arrhenius:'X 为绝对温度 K，Y 为正速率。',current:'输入电流单位 A，面积单位 cm²。',resistance:'X 电压 V，Y 电流 A。计算 V/I。',conductance:'X 电压 V，Y 电流 A。计算 I/V。',blank:'按相同横坐标逐点相减，横轴和信号单位应一致。',cut:'仅用于折线显示，断开所选范围，原始数据保持不变。',inset:'选取横轴范围，插图按局部纵轴范围自动放大。'}
  let ui=hints[k]?'<p>'+hints[k]+'</p>':''
  if(k==='reflection'){
   if(/^(?:d \(Å\)|Q \(Å|θ \(°\)|光子能量|1000\/T)/.test(t.columns[s.x]))throw Error('当前横轴不是 2θ（度），请还原 2θ 后重新拟合')
   if(!fit.length)throw Error('请先选择「自动拟合」，确认 2θ 峰位与半高宽')
   ui+=sel('whichPeak','2θ 峰位（°）',Object.fromEntries(fit.map((p,i)=>[i,fmt(p.center)+' · FWHM '+fmt(p.fwhm)])),0)
  }
  if(spectral.includes(k))ui+=waveBox()
  if(k==='reflection')ui+=row(inp('instrument','仪器 FWHM（°）','','number','step="any"'),inp('factor','形状因子 K',.9,'number','step="any"'))+inp('hkl','可选 · 立方晶系 h k l（空格分隔）','','text','placeholder="例如 1 1 1"')
  if(one||two.includes(k)||k==='weibull')ui+=sel('operand','处理对象',{...(one?{all:'所有显示的 Y',x:'横轴 X'}:{}),oneY:'当前曲线 · '+t.columns[at]},one?'all':'oneY')
  if(filters.includes(k))ui+=sel('strength','强度',{0:'轻微',1:'标准',2:'较强'},1)
  if(two.includes(k)||['plus','minus','times','divide'].includes(k))ui+=sel('other','运算对象',{...(!two.includes(k)?{scalar:'固定数值'}:{}),...names(t)},two.includes(k)?s.ys.find(i=>i!==at)??t.columns.findIndex((_,i)=>i!==at&&i!==s.x):'scalar')
  if(custom.includes(k))ui+=inp('scalar',({current:'面积（cm²）',power:'指数',align:'目标 X',offset:'间距倍数'})[k]||'数值',k==='power'?2:k==='align'?0:k==='current'?'':1,'number','step="any"')
  if(span.includes(k))ui+=row(inp('lo','起始 X',+(lo+(hi-lo)*.35).toPrecision(6),'number','step="any"'),inp('hi','结束 X',+(lo+(hi-lo)*.55).toPrecision(6),'number','step="any"'))
  if(k==='refline')ui+=row(sel('orient','方向',{x:'竖线 X',y:'横线 Y'},'x'),inp('pos','数值',+((lo+hi)/2).toPrecision(6),'number','step="any"'))+inp('tag','可选文字')
  if(k==='refline'||k==='band')ui+=inp('refcolor','颜色','#ce603b','color')
  if(['cubic','interp'].includes(k))ui+=inp('count','点数',t.rows.length,'number')+'<p>在原 X 范围内重采样当前曲线，不外推。</p>'
  dialog(labels[k],ui+'<p><button id="apply" class="primary">应用</button></p>')
  change('wave',v=>$('otherWave').hidden=v!=='manual')
  if($('scalar'))change('other',v=>$('scalar').parentElement.hidden=v!=='scalar')
  on('apply',async()=>{
   const n=id=>{const value=$(id).value;if(!value.trim()||!Number.isFinite(+value))throw Error('请填写有效数值');return +value}
   let args={}
   if(spectral.includes(k)){
    args.wave=$('wave').value==='manual'?n('lambda'):n('wave')
    if(!(args.wave>0&&args.wave<100))throw Error('请先确认仪器波长')
   }
   if(k==='reflection'){
    const p=fit[n('whichPeak')],hkl=$('hkl').value.trim()
    const params={...args,angle:p.center,width:p.fwhm,instrument:n('instrument'),factor:n('factor'),hkl:hkl?hkl.split(/[，,\s]+/).map(Number):null}
    const result=await post('bench/reflection',params)
    act(()=>{s.reflection={params,result};s.wave=args.wave
     if(s.fit.settings.kind==='XRD'){
      s.fit.settings.wavelength=args.wave
      for(const r of s.fit.peaks)if(r.center>0&&r.center<180)r.d=args.wave/(2*Math.sin(r.center*Math.PI/360))
      s.fit.notes=s.fit.notes.filter(a=>!a.includes('未确认波长'))
     }
     track('reflection','XRD 单峰估算',params,[JSON.stringify(result)])})
    return stats()
   }
   if($('operand'))args.axis=$('operand').value==='x'?'x':'y'
   if($('operand')?.value==='oneY')args.single=true
   if($('other')&&$('other').value!=='scalar')args.other=n('other')
   else if(custom.includes(k))args.n=n('scalar')
   if($('strength'))args.strength=n('strength')
   if($('count'))args.count=n('count')
   if(span.includes(k)){
    args.low=n('lo');args.high=n('hi')
    if(!(args.low<args.high))throw Error('起始 X 应小于结束 X')
    if(['cut','inset'].includes(k)&&(args.low<=lo||args.high>=hi||values.filter(x=>x>=args.low&&x<=args.high).length<2))throw Error('请在数据范围内选择至少两点')
   }
   if(charts.includes(k)||k==='offset'){
    let ref
    if(k==='refline'||k==='band')ref={kind:k==='band'?'band':$('orient').value,color:$('refcolor').value,n:k==='band'?args.low:n('pos'),end:args.high,label:$('tag')?.value||''}
    if(k==='offset'&&!(args.n>0))throw Error('间距需大于零')
    act(()=>{
     if(ref)(s.refs??=[]).push(ref)
     else if(k==='offset'){s.offsetScale=args.n;s.type='stack'}
     else {s.type='line';view();s[k]=[args.low,args.high]}
    },'已添加。可撤销，或从「处理记录」移除标注。')
    D.close();return
   }
   return compute(k,args)
  })
 }

 async function run(k){
  if(busy)throw Error('上一步还在计算，请稍候')
  if(axes.includes(k))return chooseAxis(k)
  if(k==='reset'||k==='flip'){
   act(()=>{if(k==='flip')s.flipX=!s.flipX;else view()},labels[k]);D.close();return
  }
  if(['fit','peaks'].includes(k)){D.close();return analyze(k)}
  if(filters.includes(k)&&!D.open)return compute(k,{strength:1})
  if([...spectral,...custom,...two,...charts,...filters,'weibull','arrhenius','crop','direct','indirect','resistance','conductance','interp','cubic',...Object.keys(groups['变换'])].includes(k))return options(k)
  return compute(k)
 }
 async function compute(k,args={},allow=false){
  if(busy)throw Error('正在处理')
  const at=series(),t=s.table,base=s,oldX=s.x,ys=args.single||[...two,'regress','align','weibull'].includes(k)?[at]:s.ys.slice()
  const prior={x:s.x,ys:[...s.ys],type:s.type,cols:t.columns.length,xlabel:s.xlabel,ylabel:s.ylabel,styles:clone(s.styles),err:s.err}
  const {single,...params}=args
  if(args.other!=null&&two.includes(k)&&args.other===at)throw Error('请选择另一列作为参考')
  const op=({blank:'minus',diff:'minus',ratio:'divide'})[k]||k
  const axis=xops.includes(k)?'x':args.axis||'y'
  const job={...params,data:t,x:s.x,ys,op,axis},state=JSON.stringify(job)
  busy=true
  say('正在分析 · '+labels[k])
  try{
   let a=await post('bench/compute',job)
   if(base!==s||JSON.stringify(job)!==state)throw Error('表格已经变化，未应用结果')
   if(a.masked&&!allow)return confirmMask(a.masked,()=>compute(k,args,true))
   let xAxis=axis==='x'||k==='align'
   if(!a.grid&&a.values&&a.values.length+t.columns.length>64)throw Error('已达到 64 列上限，请还原或分批处理')
   const label=(axis==='x'?'X · ':'')+labels[k],outNames=[]
   const record={...args,x:oldX,ys,inputs:[t.columns[oldX],...ys.map(j=>t.columns[j])]}
   if(filters.includes(k)){
    const h=args.strength??1
    record.filter=({asls:{lambda:[1e4,1e6,1e8][h],asymmetry:.01,iterations:10},snip:{halfWindow:Math.min([10,30,80][h],Math.floor((t.rows.length-1)/2))},gauss:{sigma:[.8,1.5,3][h]}})[k]||{window:Math.min([5,9,17][h],2*Math.floor((t.rows.length-1)/2)+1),degree:k==='sg'?2:undefined}
   }
   act(()=>{
    original()
    invalidate();view();s.type='line'
    if(args.wave)s.wave=args.wave
    if(a.order||a.grid){
     prior.table=clone(t)
     if(a.order){
      t.rows=a.order.map(i=>t.rows[i])
      if(t.categories?.length)t.categories=a.order.map(i=>t.categories[i])
     }else{
      const names=ys.map(j=>t.columns[j])
      s.table={name:t.name,categories:[],columns:[k==='weibull'?'ln(t)':k==='arrhenius'?'1000/T (K⁻¹)':t.columns[oldX],...names.map(n=>k==='weibull'?'ln[−ln(1−F)]':k==='arrhenius'?'ln('+n+')':n)],rows:a.grid.map((x,i)=>[x,...a.values.map(r=>r[i])])}
      s.styles={};s.x=0;s.ys=ys.map((_,i)=>i+1)
      if(k==='weibull'||k==='arrhenius')s.type='scatter'
      delete s.xlabel;delete s.ylabel
     }
    }else{
     let start=t.columns.length
     for(let [j,values] of a.values.entries()){
      let from=xAxis?oldX:ys[j],name=k==='repeat'?['平均值','样本 SD'][j]:effects[k]||labels[k]+' · '+t.columns[from]
      if(effects[k]&&!xAxis&&ys.length>1)name+=' · '+t.columns[from]
      name=unique(t,name)
      outNames.push(name);t.columns.push(name);t.rows.forEach((row,i)=>row.push(values[i]))
      if(s.styles[from])s.styles[start+j]={...s.styles[from]}
     }
     if(xAxis){s.x=start;delete s.xlabel}
     else if(k==='repeat'){s.ys=[start];s.err=start+1;s.type='error';delete s.ylabel}
     else if(k==='regress'){s.ys=[at,start];s.styles[start]={...s.styles[at],color:'#cf5b37',dash:'dash',width:2.6,radius:3}}
     else {s.ys=a.values.map((_,j)=>start+j);s.ylabel=s.ys.length>1?effects[k]||labels[k]:undefined}
    }
    if(xAxis||a.grid){prior.refs=s.refs;prior.inset=s.inset;s.refs=[];delete s.inset}
    else if(!a.order&&k!=='regress'){prior.refs=s.refs;s.refs=s.refs?.filter(r=>r.kind!=='y')}
    ctx.pick(s.ys[0])
    track(k,label,{...record,outputs:outNames},a.notes,prior)
   },label+' · '+(a.notes.join(' ')||'已处理 '+ys.length+' 条曲线，可在处理记录中复核'))
   D.close();return true
  }finally{busy=false}
 }
 function compare(){
  const base=s.original
  if(!base)throw Error('旧工程没有导入时的快照')
  const svg=q=>'<svg viewBox="0 0 900 590" width="100%">'+chart({...s,...q,type:'line',fit:null,cut:null,refs:[],inset:null,xmin:null,xmax:null,ymin:null,ymax:null,title:'',xlabel:null,ylabel:null},900,590)+'</svg>'
  dialog('原图对比','<div class="pair"><div>导入时'+svg({...base,styles:{}})+'</div><div>当前工作表'+svg({})+'</div></div><p>分别按各自的范围显示，比较前请核对坐标与单位。</p>',true)
 }
 function historyPanel(){
  const log=s.steps.map((h,i)=>'<details><summary>'+(i+1)+'　'+esc(h.label||h.method)+'</summary><p>'+esc((h.notes||[]).join(' '))+'</p><pre>'+esc(JSON.stringify({time:h.time,params:h.params},null,2))+'</pre></details>').join('')
  dialog('处理记录',chips(btn('compare','原图对比'),btn('stepback','移除末次运算'),btn('clearrefs','清除定值线与插图'),btn('templates','预设'),btn('audit','导出记录'))+(log||'<p>暂无数值操作</p>')+'<h3>来源</h3>'+(s.source||[]).map(a=>'<p>'+esc(a.name)+'</p><pre>'+esc(a.hash)+'</pre>').join(''),true)
  $('stepback').disabled=!s.steps.at(-1)?.before
  on('compare',compare);on('templates',presets)
  on('stepback',()=>{
   act(()=>{
    const {before:b}=s.steps.pop()
    if(b.table)s.table=b.table
    else {s.table.columns.length=b.cols;s.table.rows.forEach(r=>r.length=b.cols)}
    for(const a of ['x','ys','type','xlabel','ylabel','styles','err'])s[a]=b[a]
    if('refs' in b)s.refs=b.refs
    if('inset' in b)s.inset=b.inset
    ctx.pick(s.ys[0]);invalidate();view()
   },'已移除上一步数值运算')
   D.close()
  })
  on('audit',()=>download(new Blob([JSON.stringify({source:s.source,notices:s.notices,steps:s.steps.map(({before,...a})=>a),fit:s.fit?.settings,reflection:s.reflection},null,2)]),'处理记录.json'))
  on('clearrefs',()=>{act(()=>{s.refs=[];delete s.inset;delete s.cut});D.close()})
 }
 function presets(){
  const key='DEV21.plot.recipes',saved=JSON.parse(localStorage.getItem(key)||'[]')
  const options=[{name:'XRD · 扣背景 → 归一化',steps:[['asls',{strength:1}],['max',{}]]},{name:'多谱 · 归一化 → 堆叠',steps:[['max',{}],['axis',{type:'stack'}]]},{name:'常规 · SG 轻平滑 → 归一化',steps:[['sg',{strength:0}],['max',{}]]},...saved]
  dialog('处理预设','<p>按顺序用于当前可见曲线。每步均可单独撤销，遇到无效输入即停止。</p>'+chips(...options.map((z,i)=>btn('recipe'+i,esc(z.name))))+'<hr>'+row(inp('recipe','保存当前步骤为','我的处理 '+(saved.length+1)),btn('memo','记住预设'))+'<p class="sub">只记住本机处理顺序和选项，不保存样本数据。手工编辑、指定列运算、单峰估算和拟合不自动重放。</p>')
  on('memo',()=>{
   const steps=[]
   for(let h of s.steps){
    if(h.method==='axis')steps.push(['axis',{type:h.params.type}])
    else if(h.before&&h.params.other==null&&!h.params.single){
     const {x,ys,outputs,inputs,filter,...args}=h.params
     steps.push([h.method,args])
    }else throw Error('记录含不可复用的步骤，请在编辑、拟合或指定列运算前保存预设')
   }
   if(!steps.length)throw Error('请先执行数据处理')
   saved.push({name:$('recipe').value||'我的处理',steps})
   localStorage.setItem(key,JSON.stringify(saved));presets()
  })
  options.forEach((z,i)=>on('recipe'+i,async()=>{
   D.close()
   for(const [k,p] of z.steps){
    if(k==='axis'){chooseAxis(p.type);if(D.open)return}
    else if(!await compute(k,p))return
   }
  }))
 }
 function peakRows(){
  return [['峰位','FWHM','峰高','面积','R²','η','d (Å)'],...(s.fit?.peaks||[]).map(p=>[p.center,p.fwhm,p.height,p.area,p.r2,p.eta,p.d])]
 }
 function fitRows(){
  const fit=s.fit
  return (fit?.segments||[]).flatMap(a=>a.y.map((v,j)=>[fit.x[a.start+j],fit.y[a.start+j],v,fit.y[a.start+j]-v]))
 }
 function stats(){
  const f=s.fit,table=peakRows(),r=s.reflection
  dialog('峰表与拟合结果','<p>'+esc(s.table.columns[f.yKey])+' · '+esc(f.settings.model)+'　'+(f.segments?.length?'宽度沿用 X 单位，面积为模型全峰积分。':'局部极大值，未拟合。')+'</p><div class="scroll"><table>'+table.map((a,i)=>'<tr>'+a.map(n=>'<td>'+esc(i?fmt(n):n)+'</td>').join('')+'</tr>').join('')+'</table></div>'+
   (domain()==='XRD'?'<p>'+(s.wave?'λ = '+esc(s.wave)+' Å':'未确认波长，暂不计算 d。')+'</p>':'')+
   (r?'<h3>单峰估算 · 2θ = '+esc(fmt(r.params.angle))+'°</h3><p>'+Object.entries(r.result).map(([k,v])=>esc(k)+'　'+esc(fmt(v))).join('　')+'</p><p>仪器展宽 '+esc(r.params.instrument)+'° · K = '+esc(r.params.factor)+' · 高斯近似，仅供核对。</p>':'')+
   '<p class="sub">'+esc((f.notes||[]).join(' '))+'</p>'+chips(btn('peakCsv','峰表 CSV'),btn('exportStats','导出完整结果'),btn('book','Excel 工作簿'),domain()==='XRD'?btn('scherrer','单峰尺寸与晶格'):'')+'<details><summary>拟合参数</summary><pre>'+esc(JSON.stringify(f.settings,null,2))+'</pre></details>',true)
  on('peakCsv',()=>download(plain(csv(table)),'峰表.csv'))
  on('exportStats',()=>download(new Blob([JSON.stringify({...f,reflection:s.reflection},null,2)]),'拟合与参数.json'))
  on('scherrer',()=>options('reflection'));on('book',excel)
 }

 async function excel(){
  const history=[['来源 / 步骤','记录'],...(s.source||[]).map(a=>[a.name,a.hash]),...(s.notices||[]).map(a=>['导入提示',a])]
  for(let h of s.steps)for(let line of split(JSON.stringify({time:h.time,params:h.params,notes:h.notes}),245))history.push([h.label||h.method,line])
  if(s.fit)for(let line of split(JSON.stringify(s.fit.settings),245))history.push(['峰设置',line])
  const b=await post('bench/excel',{data:s.table,raw:source(),history,peaks:s.fit?peakRows():[],fit:fitRows()},true)
  download(b,'科研数据与记录.xlsx')
 }
 async function batch(){
  const q=s,t=q.table,parts={},key=q.ys.slice()
  if(t.rows.length*key.length>2e6)throw Error('请分批导出，每次最多 200 万点')
  for(let [i,k] of key.entries()){
   const name=String(i+1).padStart(2,'0')+'-'+t.columns[k].replace(/[\\/:*?"<>|\x00-\x1f]/g,'_').slice(0,68)
   parts[name+'.csv']=strToU8(csv([[t.columns[q.x],t.columns[k]],...t.rows.map(r=>[r[q.x],r[k]])]))
   const v={...q,ys:[k],title:t.columns[k],type:['stack','multi','water','dual','error','heat','box','fit'].includes(q.type)?'line':q.type,fit:null,legend:false}
   const g=chart(v,900,900*q.hh/q.mm)
   parts[name+'.svg']=strToU8('<svg xmlns="http://www.w3.org/2000/svg" width="'+q.mm+'mm" height="'+q.hh+'mm" viewBox="0 0 900 '+(900*q.hh/q.mm)+'">'+g+'</svg>')
  }
  parts['记录.json']=strToU8(JSON.stringify({source:q.source,notices:q.notices,steps:q.steps.map(({before,...v})=>v)},null,2))
  download(new Blob([zipSync(parts,{level:4})]),'逐曲线数据与矢量图.zip')
 }
 function exports(){
  if(s.mode!=='plot'||!s.table)return
  F.insertAdjacentHTML('beforeend','<h3>数据与分析</h3>'+chips(btn('exportCSV','工作表 CSV'),btn('excel','Excel 含原始表'),btn('batch','逐曲线 CSV + SVG'),s.fit?btn('peakCsv','峰表 CSV'):''))
  on('exportCSV',()=>download(plain(csv([s.table.columns,...s.table.rows])),'工作表.csv'))
  on('excel',excel);on('batch',batch);on('peakCsv',()=>download(plain(csv(peakRows())),'峰表.csv'))
 }
 const inside=(p,v)=>v&&p.x>=v.left&&p.x<=v.right&&p.y>=v.top&&p.y<=v.bot
 function xy(p,v){
  let fx=(p.x-v.left)/(v.right-v.left),fy=(v.bot-p.y)/(v.bot-v.top)
  if(v.flipX)fx=1-fx
  return [v.xa+fx*(v.xb-v.xa),v.ya+fy*(v.yb-v.ya)]
 }
 function extent(x,y,z,w,v){
  const a=v.logX?10**x:x,b=v.logX?10**z:z,c=v.logY?10**y:y,d=v.logY?10**w:w
  if([a,b,c,d].every(Number.isFinite)&&a<b&&c<d&&(!v.logX||a>0)&&(!v.logY||c>0))Object.assign(s,{xmin:a,xmax:b,ymin:c,ymax:d})
 }
 const active=()=>s?.mode==='plot'&&s.table&&s.view&&!s.view.cut&&!['box','heat'].includes(s.type)&&!D.open
 let start=0
 A.addEventListener('wheel',e=>{
  if(!active())return
  const p=point(e),v=s.view
  if(!inside(p,v))return
  e.preventDefault()
  if(performance.now()-start>500)saveBefore()
  start=performance.now()
  const [x,y]=xy(p,v),f=e.deltaY>0?1.22:1/1.22
  extent(x+(v.xa-x)*f,y+(v.ya-y)*f,x+(v.xb-x)*f,y+(v.yb-y)*f,v)
  render();remember()
 },{passive:false})
 A.addEventListener('pointerdown',e=>{
  if(!active()||e.button!==0||e.target.closest('[data-id],[data-edit]'))return
  const p=point(e)
  if(!inside(p,s.view))return
  pan={p,v:{...s.view},box:e.shiftKey,id:e.pointerId};A.setPointerCapture(e.pointerId)
 })
 A.addEventListener('pointermove',e=>{
  if(!active())return
  const p=point(e),v=s.view
  if(pan&&pan.id===e.pointerId){
   const {p:a,v:w,box}=pan
   if(!pan.moved&&Math.hypot(p.x-a.x,p.y-a.y)<4)return
   if(!pan.moved){if(!box)saveBefore();pan.moved=true}
   if(box){
    $('rubber')?.remove()
    A.insertAdjacentHTML('beforeend','<rect id="rubber" x="'+Math.min(a.x,p.x)+'" y="'+Math.min(a.y,p.y)+'" width="'+Math.abs(a.x-p.x)+'" height="'+Math.abs(a.y-p.y)+'" fill="#107467" fill-opacity=".13" stroke="#107467" pointer-events="none"/>')
   }else{
    let [ax,ay]=xy(a,w),[bx,by]=xy(p,w)
    extent(w.xa+ax-bx,w.ya+ay-by,w.xb+ax-bx,w.yb+ay-by,w)
    draw()
   }
  }else if(inside(p,v)){
   const [x,y]=xy(p,v)
   $('cursor').textContent='X '+fmt(v.logX?10**x:x)+'　Y '+fmt(v.logY?10**y:y)
  }else $('cursor').textContent=''
 })
 A.addEventListener('pointerleave',()=>{$('cursor').textContent=''})
 function up(e){
  const q=pan;pan=null;$('rubber')?.remove()
  if(!q||!active())return
  if(q.moved){
   if(q.box){
    let [ax,ay]=xy(q.p,q.v),[bx,by]=xy(point(e),q.v)
    act(()=>extent(Math.min(ax,bx),Math.min(ay,by),Math.max(ax,bx),Math.max(ay,by),q.v))
   }else{render();remember()}
  }else if(e.type==='pointerup')say('光标位置　'+$('cursor').textContent+'　·　滚轮缩放，拖动平移，Shift 框选')
 }
 A.addEventListener('pointerup',up);A.addEventListener('pointercancel',up)
 return {init,receive,drop,shortcuts,menu,run,chooseAxis,stats,exports,mark}
}
