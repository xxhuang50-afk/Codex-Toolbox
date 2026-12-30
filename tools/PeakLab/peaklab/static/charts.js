// Layout in logical units. Export keeps the same viewBox at every target size.
export const colors=['#146ba1','#d26332','#148477','#774eb1','#b49715','#44566c']
export const types={line:'折线图',scatter:'散点图',bar:'柱状图',dual:'双 Y 轴',stack:'堆叠曲线',water:'瀑布图',log:'对数 Y',logx:'对数 X',logxy:'双对数',heat:'热力图',box:'箱线图',error:'误差棒',multi:'多子图',fit:'拟合与残差'}
export const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'}[c]))
const f=n=>Math.round(n*1000)/1000
export const dash=(n)=>n==='dash'?'10 6':n==='dot'?'2 5':'none'
function extent(values,lo,hi,extend=.07){
 let a=Infinity,b=-Infinity
 for(let v of values)if(Number.isFinite(v)){a=Math.min(a,v);b=Math.max(b,v)}
 if(!Number.isFinite(a))throw Error('没有有效数值，请检查所选列或对数范围')
 const pad=(b-a||Math.abs(b)||1)*extend
 a=lo==null||lo===''?a-pad:+lo;b=hi==null||hi===''?b+pad:+hi
 if(!(b>a)||!Number.isFinite(b-a))throw Error('坐标最大值须大于最小值')
 return [a,b]
}
function quantile(v,p){const n=(v.length-1)*p,i=Math.floor(n);return v[i]+(v[Math.ceil(n)]-v[i])*(n-i)}
export function chart(s,W,H){
 const t=s.table,C=t.columns,R=t.rows,X=s.x,Y=s.ys,v=s.type
 if(!Y.length)throw Error('请至少选择一条曲线')
 if(v==='dual'&&Y.length!==2)throw Error('双 Y 轴需要两列 Y 数据，请在右侧勾选两列')
 if(v==='error'&&(s.err===X||s.err===Y[0]||!C[s.err]))throw Error('请在右侧选择独立的误差列')
 if(v==='error'&&R.some(r=>r[s.err]!=null&&r[s.err]<0))throw Error('误差不得为负')
 const logY=v==='log'||v==='logxy',logX=v==='logx'||v==='logxy'
 const Xval=n=>logX?(n>0?Math.log10(n):null):n
 const lim=n=>{if(n==null||n==='')return '';if(logX&&n<=0)throw Error('对数 X 范围应大于零');return Xval(n)}
 const YS=v==='error'?[Y[0]]:Y, A=s.fit, sz=s.fontSize, c=s.ink, F=esc(s.family), B=s.bold?700:400
 let out='',legend=''
 const text=(x,y,title,id='',anchor='middle',extra='',size=sz)=>'<text x="'+f(x)+'" y="'+f(y)+'" text-anchor="'+anchor+'" font-size="'+size+'" fill="'+c+'" '+(id?'data-edit="'+id+'" ':'')+extra+'>'+esc(title)+'</text>'
 const path=(d,col=c,w=1.4,style='solid',extra='')=>'<path d="'+d+'" stroke="'+col+'" stroke-width="'+w+'" stroke-dasharray="'+dash(style)+'" fill="none" '+extra+'/>'
 const line=(x,y,x2,y2,...p)=>path('M'+f(x)+' '+f(y)+'L'+f(x2)+' '+f(y2),...p)
 const fmt=x=>s.digits===''||s.digits==null?(Math.abs(x)<.001&&x!==0||Math.abs(x)>=1e5?x.toExponential(2):String(+x.toPrecision(5))):x.toFixed(s.digits)
 const resid=v==='fit'&&A?.segments?.length
 const panels=v==='multi'?YS.map(k=>[k]):resid?[[YS[0]],[]]:[YS]
 const left=117,right=W-(v==='dual'?105:46),wid=right-left
 const unit=(H-112)/panels.length
 if(unit<78)throw Error('子图过多，请增大画幅高度或减少曲线')
 const px=R.map(r=>Xval(r[X])),xspan=extent(px,lim(s.xmin),lim(s.xmax),v==='bar'?.6/Math.max(1,px.length-1):.025)
 let [xa,xb]=v==='box'?[-.6,YS.length-.4]:xspan
 const cut=v==='line'&&s.cut&&s.cut[0]>xa&&s.cut[1]<xb?s.cut:null
 const drop=cut?cut[1]-cut[0]:0, gap=cut ? .035 : 0
 const xr=n=>{let x=Xval(n);return ((x-xa-(cut&&x>=cut[1]?drop:0))/(xb-xa-drop))*(1-gap)+(cut&&x>=cut[1]?gap:0)}
 const xx=n=>left+(s.flipX?1-xr(n):xr(n))*wid
 const gapAt=cut?xr(cut[0]):0
 const xi=r=>{r=s.flipX?1-r:r;if(cut&&r>gapAt&&r<gapAt+gap)return null
  let a=xa+r/(1-gap)*(xb-xa-drop)+(cut&&r>=gapAt+gap?drop-gap/(1-gap)*(xb-xa-drop):0)
  return logX?10**a:a}
 const title=s.title??t.name.replace(/\.[a-z0-9]+$/i,'')
 out+=text(W/2,33,title,'title','middle','font-weight="600"',sz+5)
 const style=k=>s.styles[k]||{color:colors[Math.max(0,Y.indexOf(k))%colors.length],width:2.6,dash:'solid',mark:'dot',radius:4}
 for(let [pi,keys] of panels.entries()){
  const residual=keys.length===0
  const top=65+pi*unit,bot=top+unit-27,h=bot-top
  const block=v==='stack'||v==='water'
  const ranges=keys.map(k=>extent(R.map(r=>r[k]),'','',.05))
  let span=0
  for(const [a,b] of ranges)span=Math.max(span,b-a)
  const val=(y,j)=>y==null?null:logY?(y>0?Math.log10(y):null):block?y+j*span*(s.offsetScale??1):y
  let ys=[], fitline=[],diff=[]
  if(A&&A.yKey===YS[0])for(const seg of A.segments){
   fitline.push(seg.y.map((y,i)=>[A.x[seg.start+i],y]))
   diff.push(seg.y.map((y,i)=>[A.x[seg.start+i],A.y[seg.start+i]-y]))
  }
  for(let j=0;j<keys.length;j++)if(v!=='dual'||j===0)for(const r of R){
   if(logX&&!(r[X]>0))continue
   const y=val(r[keys[j]],j)
   if(y!=null)ys.push(y)
   if(v==='error'&&y!=null&&r[s.err]!=null)ys.push(y-r[s.err],y+r[s.err])
  }
  if(residual)ys=diff.flat().map(p=>p[1])
  if(v==='bar')ys.push(0)
  const ylim=n=>{
   if(residual||n==null||n==='')return ''
   if(!logY)return n
   if(n<=0)throw Error('对数轴的上下限须输入原始单位的正数')
   return Math.log10(n)
  }
  let [ya,yb]=extent(ys,ylim(s.ymin),ylim(s.ymax))
  const yy=(n,j=0)=>{let [a,b]=v==='dual'&&j===1?ranges[1]:[ya,yb];return bot-(n-a)/(b-a)*h}
  const clip='panel'+pi
  out+='<defs><clipPath id="'+clip+'"><rect x="'+left+'" y="'+top+'" width="'+wid+'" height="'+h+'"/></clipPath></defs>'
  out+=line(left,top,left,bot)+line(left,bot,right,bot)
  for(let q=0;q<=s.ticks;q++){
   const r=q/s.ticks,y=bot-r*h,x=left+r*wid,yn=ya+(yb-ya)*r
   if(s.grid&&q>0)out+=line(left,y,right,y,'#d7dfe3',1,'dot')
   if(v!=='heat')out+=line(left-5,y,left,y)+text(left-10,y+5,fmt(logY?10**yn:yn),'yRange','end','',Math.min(sz-3,13))
   if(v==='dual')out+=line(right,top,right,bot)+text(right+9,y+5,fmt(ranges[1][0]+r*(ranges[1][1]-ranges[1][0])),'','start','',sz-3)
   if(pi===panels.length-1&&v!=='box'&&xi(r)!=null)out+=line(x,bot,x,bot+6)+text(x,bot+sz+7,fmt(xi(r)),'xRange','middle','',sz-3)
  }
  if(pi===panels.length-1&&v!=='box')out+=text((right+left)/2,H-12,s.xlabel??C[X],'xlabel')
  if(v!=='heat'){
   const yp=(top+bot)/2, label=residual?'残差':v==='multi'?C[keys[0]]:(s.ylabel??(keys.length===1||v==='dual'?C[keys[0]]:'Y'))+(block?'（错位显示）':'')
   out+=text(23,yp,label,residual?'':v==='multi'?'name'+keys[0]:'ylabel','middle','transform="rotate(-90 23 '+yp+')"')
   if(v==='dual')out+=text(W-13,yp,C[keys[1]],'name'+keys[1],'middle','transform="rotate(90 '+(W-13)+' '+yp+')"')
  }
  let plot=''
  if(v==='heat')out+=text(right,top-13,'蓝 '+fmt(ya)+'   →   橙 '+fmt(yb),'','end','',sz-4)
  const poly=(pts,col,w,d,attrs='')=>{
   let cmd='M',ds=[]
   for(let p of pts){if(p==null){cmd='M';continue}ds.push(cmd+f(p[0])+' '+f(p[1]));cmd='L'}
   return path(ds.join(''),col,w,d,attrs)
  }
  keys.forEach((k,j)=>{
   const sty=style(k),col=sty.color,attr='data-edit="curve'+k+'"',rad=sty.radius
   if(v==='box'){
    const seq=R.map(r=>r[k]).filter(Number.isFinite).sort((a,b)=>a-b),x=xx(j),w=wid/keys.length*.45
    const [t0,t1,t2,t3,t4]=[0,.25,.5,.75,1].map(p=>yy(quantile(seq,p)))
    plot+=line(x,t0,x,t4,col,2)+line(x-w/4,t0,x+w/4,t0,col,2)+line(x-w/4,t4,x+w/4,t4,col,2)+'<rect x="'+(x-w/2)+'" y="'+t3+'" width="'+w+'" height="'+(t1-t3)+'" fill="white" stroke="'+col+'" stroke-width="2" '+attr+'/>'+line(x-w/2,t2,x+w/2,t2,col,3)
    out+=text(x,bot+sz+8,C[k],'name'+k)
   }else if(v==='heat'){
    const rh=h/keys.length
    out+=text(left-8,top+(j+.5)*rh,C[k],'name'+k,'end','',sz-4)
    if(keys.length*R.length>50000)throw Error('热图最多 50000 个单元格')
    R.forEach((r,i)=>{
     if(r[k]==null||r[X]==null)return
     let cell=wid/Math.max(1,R.length)
     const x=xx(r[X]),a=i&&R[i-1][X]!=null?(x+xx(R[i-1][X]))/2:x-cell/2,b=i+1<R.length&&R[i+1][X]!=null?(x+xx(R[i+1][X]))/2:x+cell/2
     plot+='<rect x="'+Math.min(a,b)+'" y="'+(top+j*rh)+'" width="'+(Math.abs(b-a)+.1)+'" height="'+rh+'" fill="hsl('+(215-186*(r[k]-ya)/(yb-ya))+' 71% 50%)"><title>'+esc(r[k])+'</title></rect>'
    })
   }else{
    const points=R.map((r,i)=>{
     if(Xval(r[X])==null||val(r[k],j)==null||cut&&r[X]>cut[0]&&r[X]<cut[1])return null
     const x=xx(r[X])+(v==='water'?j*8:0),y=yy(val(r[k],j),j)
     if(v==='bar'){
      const w=wid/R.length*.72/keys.length
      plot+='<rect x="'+(x+(j-keys.length/2)*w)+'" y="'+Math.min(y,yy(0))+'" width="'+w+'" height="'+Math.abs(y-yy(0))+'" fill="'+col+'" '+attr+'/>'
     }else if(v==='error'&&r[s.err]!=null){
      const a=yy(r[k]-r[s.err]),b=yy(r[k]+r[s.err])
      plot+=line(x,a,x,b,col)+line(x-5,a,x+5,a,col)+line(x-5,b,x+5,b,col)
     }
     if(v==='scatter'||v==='error'||s.markers){
      if(R.length>30000)throw Error('散点过多，请分段导入或切换折线图')
      plot+=sty.mark==='square'?'<rect x="'+(x-rad)+'" y="'+(y-rad)+'" width="'+rad*2+'" height="'+rad*2+'" fill="'+col+'" '+attr+'/>':'<circle cx="'+x+'" cy="'+y+'" r="'+rad+'" fill="'+col+'" '+attr+'/>'
     }
     return [x,y]
    })
    if(cut)for(let i=points.length-1;i>0;i--)if(points[i]&&points[i-1]&&(R[i][X]>=cut[1])!==(R[i-1][X]>=cut[1]))points.splice(i,0,null)
    if(!['bar','scatter'].includes(v))plot+=poly(points,col,sty.width,sty.dash,attr)
   }
   if(pi===0&&!['multi','box','heat'].includes(v)&&s.legend){
    const y=j*(sz+9)
    const caption=s.source?.length>1&&C[k].includes(' · ')?C[k].split(' · ').slice(-2).join(' · '):C[k]
    const name=caption.length>18?caption.slice(0,16)+'…':caption
    legend+=line(0,y,29,y,col,sty.width,sty.dash)+text(37,y+5,name,'name'+k,'start','',Math.min(sz-2,202/(name.length+1)))
   }
  })
  if(A&&!cut&&(residual||keys.includes(A.yKey))&&['fit','line','scatter'].includes(v)){
   for(let ps of residual?diff:fitline)plot+=poly(ps.map(([x,y])=>[xx(x),yy(y)]),'#d9502b',2.1,'dash')
   if(residual)plot+=line(left,yy(0),right,yy(0),c,1)
   else for(let p of A.peaks.slice(0,40))if(p.center>=xa&&p.center<=xb&&p.apex>=ya&&p.apex<=yb)out+=text(xx(p.center),Math.max(top-3,yy(p.apex)-9),+p.center.toPrecision(6),'','middle','',sz-3)
  }
  if(pi===0&&v!=='box'&&v!=='heat'){
   if(cut){
    const a=xx(cut[0]),b=xx(cut[1])
    out+='<rect x="'+Math.min(a,b)+'" y="'+(bot-4)+'" width="'+Math.abs(b-a)+'" height="8" fill="'+s.bg+'"/>'+line(a-4,bot+5,a+4,bot-5)+line(b-4,bot+5,b+4,bot-5)
   }
   for(const r of s.refs||[]){
    if(r.kind==='y'&&(!logY||r.n>0)){
     const y=yy(logY?Math.log10(r.n):r.n)
     plot+=line(left,y,right,y,r.color,2,'dash')+text(right-8,y-6,r.label||r.n,'','end','',sz-3)
    }else if(r.kind==='x'&&(!logX||r.n>0)&&!(cut&&r.n>cut[0]&&r.n<cut[1])){
     const x=xx(r.n)
     plot+=line(x,top,x,bot,r.color,2,'dash')+text(x+5,top+20,r.label||r.n,'','start','',sz-3)
    }else if(r.kind==='band'&&(!logX||r.n>0)){
     const a=xx(r.n),b=xx(r.end)
     plot='<rect x="'+Math.min(a,b)+'" y="'+top+'" width="'+Math.abs(a-b)+'" height="'+h+'" fill="'+r.color+'" opacity=".14"/>'+plot
    }
   }
   if(s.inset&&v==='line'){
    const [a,b]=s.inset, pts=R.filter(r=>r[X]>=a&&r[X]<=b)
    if(pts.length>1){
     const [lo,hi]=extent(pts.flatMap(r=>keys.map(k=>r[k]))),w=wid*.32,ht=h*.32,u=left+22,l=top+17
     plot+='<rect x="'+u+'" y="'+l+'" width="'+w+'" height="'+ht+'" fill="'+s.bg+'" stroke="'+c+'"/>'
     for(let k of keys)plot+=poly(pts.map(r=>r[k]==null?null:[u+(r[X]-a)/(b-a)*w,l+ht-(r[k]-lo)/(hi-lo)*ht]),style(k).color,1.6,style(k).dash)
     plot+=text(u+w/2,l+ht+16,fmt(a)+' – '+fmt(b),'','middle','',13)
    }
   }
  }
  out+='<g clip-path="url(#'+clip+')">'+plot+'</g>'
  if(s.border)out+=line(left,top,right,top)+line(right,top,right,bot)
  if(pi===0)s.view={left,right,top,bot,xa,xb,ya,yb,logX,logY,flipX:!!s.flipX,cut}
 }
 if(legend)out+='<g data-id="legend" transform="translate('+(s.lx??W-220)+' '+(s.ly??94)+')">'+legend+'</g>'
 return '<g font-family="'+F+'" font-weight="'+B+'">'+out+'</g>'
}
