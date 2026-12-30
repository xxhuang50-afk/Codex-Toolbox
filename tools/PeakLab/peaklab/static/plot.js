import {$,esc,fmt,number} from './ui.js'

const palette={XRD:'#7051eb',XRR:'#0ba6a7',RC:'#ef9142',NMR:'#d45f98',FMR:'#147675',XY:'#537ddb'}
export function spark(file){
  const {kind,x,y}=file.settings
  const color=palette[kind]
  const values=file.data.rows.map(row=>row[y]??0)
  if(file.data.rows[0][x]>file.data.rows.at(-1)[x]) values.reverse()
  const data=kind==='XRR'?values.map(v=>Math.log10(Math.max(v,1e-15))):values
  const bins=Array.from({length:76},(_,i)=>data[Math.floor(i*data.length/76)])
  data.forEach((v,i)=>{const j=Math.floor(i*76/data.length); bins[j]=Math.max(bins[j],v)})
  const m=Math.min(...bins),span=Math.max(...bins)-m||1
  const path=bins.map((v,i)=>(i?'L':'M')+(4+i*.49).toFixed(1)+' '+(28-21*(v-m)/span).toFixed(1)).join('')
  return `<svg class="spark" style="background:${color}12" viewBox="0 0 45 36"><path d="${path}V29H4Z" fill="${color}18"/><path d="${path}" stroke="${color}" fill="none" stroke-width="1.5" stroke-linejoin="round" stroke-linecap="round"/></svg>`
}
function step(span,n){
  const base=10**Math.floor(Math.log10(span/n))
  return [1,2,2.5,5,10].find(v=>v*base>=span/n)*base
}
function ticks(a,b,delta){
  const vals=[]
  for(let i=Math.ceil(a/delta-1e-7);i<=b/delta+1e-7&&vals.length<100;i++)vals.push(+(i*delta).toPrecision(11))
  return vals
}
function axisNumber(n){
  if(n!==0&&(Math.abs(n)<.0001||Math.abs(n)>=1e6))return n.toExponential(1)
  return number(n)
}
function closest(xs,value){
  let l=0,r=xs.length-1
  while(l<r){const mid=(l+r)>>1;if(xs[mid]<value)l=mid+1;else r=mid}
  return l>0&&value-xs[l-1]<xs[l]-value?l-1:l
}
// Preserve extrema during screen downsampling. Scientific exports always use all samples.
function path(xs,ys,from,to,offset,X,Y,budget){
  const stride=Math.max(1,Math.floor((to-from)/budget))
  let d=''
  const add=i=>{d+=(d?'L':'M')+X(xs[i]).toFixed(2)+' '+Y(ys[i-offset]).toFixed(2)}
  for(let i=from;i<=to;i+=stride){
    let lo=i,hi=i
    for(let j=i+1;j<Math.min(i+stride,to+1);j++){
      if(ys[j-offset]<ys[lo-offset])lo=j
      if(ys[j-offset]>ys[hi-offset])hi=j
    }
    add(Math.min(lo,hi))
    if(lo!==hi)add(Math.max(lo,hi))
  }
  return d
}
export function plot(r,settings,style,state,onPeak){
  const svg=$('plot'),box=$('chart')
  if(!svg||!r)return
  const W=svg.clientWidth,H=svg.clientHeight
  if(W<100||H<100)return
  const small=W<540, residual=state.tab==='residual'
  const {x,y,peaks}=r
  const rev=settings.kind==='NMR'
  const [a,b]=state.zoom||[0,x.length-1]
  const t=style.title?58:34, left=small?61:84, right=W-(small?16:30), bottom=H-57
  const span=x[b]-x[a],pw=right-left,ph=bottom-t
  const X=v=>left+pw*(rev?(x[b]-v)/span:(v-x[a])/span)
  const xAt=px=>x[a]+span*(rev?(right-px)/pw:(px-left)/pw)
  let lo=Infinity,hi=-Infinity
  for(let i=a;i<=b;i++){lo=Math.min(lo,y[i]);hi=Math.max(hi,y[i])}
  const segments=r.segments.map(seg=>{
    const start=Math.max(seg.start,a),end=Math.min(b,seg.start+seg.y.length-1)
    const vals=residual?seg.y.map((f,i)=>y[i+seg.start]-f):seg.y
    return {start,end,vals,offset:seg.start}
  }).filter(s=>s.start<=s.end)
  if(residual){
    lo=0;hi=0
    segments.forEach(seg=>seg.vals.forEach(v=>{lo=Math.min(lo,v);hi=Math.max(hi,v)}))
  }
  const log=(style.log??(settings.kind==='XRR'))&&!residual&&lo>0&&hi>lo
  if(log){lo=Math.log10(lo);hi=Math.log10(hi)}
  if(lo===hi){lo-=.5;hi+=.5}
  if(!log&&lo>=0&&lo<.35*hi)lo=0
  const sy=log?Math.max(1,Math.ceil((hi-lo)/7)):step(hi-lo,7)
  let yl=Math.floor(lo/sy)*sy,yh=Math.ceil(hi/sy)*sy
  if(log&&yh-yl>2)yl=Math.floor(lo)
  const Y=v=>bottom-ph*((log?Math.log10(Math.max(v,10**(yl-1))):v)-yl)/(yh-yl)
  const grid='#e1e4ef'
  let html=`<defs><linearGradient id="shade" x1="0" x2="0" y1="0" y2="1"><stop stop-color="${style.color}" stop-opacity=".27"/><stop offset="1" stop-color="${style.color}" stop-opacity=".04"/></linearGradient><clipPath id="clip"><rect x="${left}" y="${t-5}" width="${pw}" height="${ph+5}"/></clipPath></defs>`
  const label=(x,y,s,cls='',anchor='middle')=>`<text x="${x}" y="${y}" text-anchor="${anchor}" class="${cls}">${esc(s)}</text>`
  if(style.title)html+=label((left+right)/2,19,style.title,'axis-title')
  for(const v of ticks(yl,yh,sy)){
    const yy=Y(log?10**v:v)
    html+=`<path d="M${left} ${yy}H${right}" stroke="${grid}" stroke-dasharray="4 4"/>`+label(left-12,yy+4,log?'1e'+v:axisNumber(v),'','end')
  }
  for(const v of ticks(x[a],x[b],step(span,Math.min(11,pw/54)))){
    const xx=X(v)
    html+=`<path d="M${xx} ${t}V${bottom}" stroke="${grid}" stroke-dasharray="4 4" opacity=".68"/><path d="M${xx} ${bottom}v5" stroke="#a8afc0"/>`+label(xx,bottom+22,axisNumber(v))
  }
  html+=`<path d="M${left} ${t}V${bottom}H${right}" fill="none" stroke="#abb2c4"/>
    <text class="axis-title" transform="translate(${small?10:19},${(t+bottom)/2}) rotate(-90)" text-anchor="middle">${esc(residual?'Residual ('+settings.y_unit+')':style.ylabel||r.ylabel)}</text>`
  html+=label((left+right)/2,H-10,style.xlabel||r.xlabel,'axis-title')
  html+='<g clip-path="url(#clip)">'
  if(!residual&&style.raw){
    const d=path(x,y,a,b,0,X,Y,W*3)
    html+=`<path d="${d}L${X(x[b])} ${bottom}L${X(x[a])} ${bottom}Z" fill="url(#shade)"/><path d="${d}" fill="none" stroke="${style.color}" stroke-width="${style.linewidth*1.27}" stroke-linejoin="round"/>`
  }
  if(residual)html+=`<path d="M${left} ${Y(0)}H${right}" stroke="#8992ae"/>`
  if(residual||style.fits)for(const seg of segments){
    const d=path(x,seg.vals,seg.start,seg.end,seg.offset,X,Y,W*3)
    html+=`<path d="${d}" fill="none" stroke="${residual?style.color:style.fit_color}" stroke-dasharray="${residual||!style.raw?'none':'5 4'}" stroke-linecap="round" stroke-width="${style.linewidth*1.48}"/>`
  }
  html+='</g>'
  if(residual&&!segments.length)html+=label((left+right)/2,H/2,'当前范围内没有拟合数据')
  let last=-100
  if(!residual&&style.labels)peaks.forEach((p,i)=>{
    const px=X(p.center),py=Y(p.apex)
    if(px<left||px>right)return
    const selected=state.selected===i,tx=Math.min(right-13,Math.max(left+13,px))
    html+=`<g data-p="${i}">`
    if(selected)html+=`<path d="M${px} ${py+5}V${bottom}" stroke="${style.color}" stroke-dasharray="3 4"/><circle cx="${px}" cy="${py}" r="10" fill="${style.color}33"/>`
    if(tx-last>49||selected){
      html+=`<path d="M${px} ${py-5}v-10" stroke="${style.color}" stroke-dasharray="2 2"/>`
      html+=label(tx,py-20,fmt(p.center,settings.kind==='RC'?4:2)+(r.unit==='°'?'°':''),'annotation')
      last=tx
    }
    html+=`<circle cx="${px}" cy="${py}" r="4.2" fill="white" stroke="${style.color}" stroke-width="2.2"/></g>`
  })
  svg.innerHTML=html+`<g id="cross" style="display:none" pointer-events="none"><path d="M0 ${t}V${bottom}" stroke="#7d86a2" stroke-dasharray="4 3"/><circle r="4" fill="${style.color}" stroke="white" stroke-width="1.6"/></g><rect id="brush" y="${t}" height="${ph}" width="0" fill="${style.color}22" pointer-events="none"/>`
  const tip=$('tooltip'),cross=$('cross')
  let start=null
  const position=e=>Math.max(left,Math.min(right,e.clientX-svg.getBoundingClientRect().left))
  function hide(){tip.hidden=true;cross.style.display='none'}
  hide()
  svg.style.cursor=state.cursor?'crosshair':'default'
  svg.onpointerleave=hide
  svg.onpointerdown=e=>{
    if(e.target.closest('[data-p]')||e.button!==0)return
    start=position(e)
    svg.setPointerCapture(e.pointerId)
  }
  svg.onpointermove=e=>{
    const px=position(e)
    if(start!==null){
      hide()
      $('brush').setAttribute('x',Math.min(start,px))
      $('brush').setAttribute('width',Math.abs(start-px))
      return
    }
    if(!state.cursor||e.clientY-svg.getBoundingClientRect().top>bottom)return hide()
    const idx=closest(x,xAt(px))
    const seg=segments.find(s=>s.start<=idx&&s.end>=idx)
    const fit=seg?.vals[idx-seg.offset]
    if(residual&&fit==null)return hide()
    const v=residual?fit:y[idx]
    cross.style.display=''
    cross.setAttribute('transform',`translate(${X(x[idx])},0)`)
    cross.lastChild.setAttribute('cy',Y(v))
    tip.innerHTML=`X &nbsp; ${fmt(x[idx])} ${esc(r.unit)}<br>${residual?'残差':'Y'} &nbsp; ${fmt(v)} ${esc(settings.y_unit)}`+(!residual&&fit!=null?'<br>拟合 &nbsp; '+fmt(fit):'')
    tip.hidden=false
    tip.style.left=Math.max(4,Math.min(box.clientWidth-tip.offsetWidth-6,px+(px>W*.7?-tip.offsetWidth:30)))+'px'
    tip.style.top=Math.max(4,Math.min(H-tip.offsetHeight-4,Y(v)-tip.offsetHeight/2))+'px'
  }
  svg.onpointercancel=()=>{start=null;$('brush').setAttribute('width',0)}
  svg.onpointerup=e=>{
    const marker=e.target.closest('[data-p]')
    if(marker)return onPeak(+marker.dataset.p)
    if(start===null)return
    const end=position(e)
    const idx=[closest(x,xAt(start)),closest(x,xAt(end))].sort((a,b)=>a-b)
    if(Math.abs(end-start)>6&&idx[1]-idx[0]>=2){
      state.zoom=idx
      plot(r,settings,style,state,onPeak)
    }
    start=null
    $('brush').setAttribute('width',0)
  }
  svg.ondblclick=()=>{state.zoom=null;plot(r,settings,style,state,onPeak)}
}
