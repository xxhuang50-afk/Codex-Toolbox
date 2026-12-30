import {$,esc,icon,fields,modal,close,check,num,input,request,fail,tell} from './ui.js'

// All calibration points stay in original preview pixel coordinates regardless of CSS zoom.
export function extractImage(file,done){
  const img=new Image()
  img.onload=()=>{
    const w=img.naturalWidth,h=img.naturalHeight
    modal('图片曲线提取',`<div class="traceGrid">
      <div><p>依次点击坐标框左下角、右上角，再点击目标曲线取色。红色覆盖线为预览值。</p>
      <canvas id="imageSource" width="${w}" height="${h}"></canvas>
      <p id="traceInfo">请标定坐标框，可点击下方按钮重新定位。</p>
      <div class="row" id="pickers">${['① 左下角','② 右上角','③ 曲线取色'].map((s,i)=>`<button data-pick="${i}" class="outline">${s}</button>`).join('')}</div></div>
      <form class="stack" id="calibrate">
       <div class="grid">${num('x0','左端 X',0)}${num('x1','右端 X',w-1)}
         ${num('y0','下端 Y',0)}${num('y1','上端 Y',h-1)}
         ${check('log_x','对数 X',false)}${check('log_y','对数 Y',false)}
         ${input('color','曲线颜色','#234c87','color')}${num('tolerance','色差容差',55,'required min=1 max=220')}</div>
       <button class="outline" id="testTrace">预览提取结果</button>
       <p>适合白底、单色、单值曲线。照片、文字、网格、同色多条曲线会影响结果。请核对覆盖线再导入。</p>
      </form></div>`,'<button class="outline" id="cancelTrace">取消</button><button class="primary" disabled id="addTrace">导入为新数据</button>','wide')
    const canvas=$('imageSource'),ctx=canvas.getContext('2d',{willReadFrequently:true})
    // Preserve the calibration grid exactly. Limit its CSS size to one source
    // pixel per device pixel, even when the tab moves between displays.
    const cap=()=>{
      if(!canvas.isConnected)return
      const ratio=window.devicePixelRatio||1
      canvas.style.maxWidth=(w/ratio)+'px'
      const query=window.matchMedia('(resolution: '+ratio+'dppx)')
      function changed(){cleanup.disconnect();if(canvas.isConnected)cap()}
      query.addEventListener('change',changed,{once:true})
      const cleanup=new MutationObserver(()=>{
        if(!canvas.isConnected){query.removeEventListener('change',changed);cleanup.disconnect()}
        else if(!query.matches)cleanup.disconnect()
      })
      cleanup.observe(document.body,{childList:true,subtree:true})
    }
    cap()
    const form=$('calibrate')
    const demo=file.sample&&file.data.name==='Raman_trace.png'
    const points=demo?[[120,510],[1140,30]]:[[0,h-1],[w-1,0]]
    if(demo)Object.entries({x0:100,y0:0,x1:1200,y1:200,color:'#2877B6'}).forEach(([k,v])=>form.elements[k].value=v)
    let mode=demo?2:0,result,iteration=0
    const buttons=[...document.querySelectorAll('[data-pick]')]
    const draw=()=>{
      ctx.drawImage(img,0,0)
      const [l,b]=points[0],[r,t]=points[1]
      ctx.strokeStyle='#138bca'
      ctx.lineWidth=Math.max(1,w/520)
      ctx.setLineDash([ctx.lineWidth*4,ctx.lineWidth*2]);ctx.strokeRect(l,t,r-l,b-t)
      ctx.setLineDash([])
      ctx.fillStyle='#513bc6'
      for(const [x,y] of points){ctx.beginPath();ctx.arc(x,y,ctx.lineWidth*3,0,7);ctx.fill()}
      if(result){
        ctx.fillStyle='#fc294d'
        const size=Math.max(2,w/260)
        for(const [x,y] of result.pixels)ctx.fillRect(x-size/2,y-size/2,size,size)
      }
      buttons.forEach((el,i)=>el.classList.toggle('active',i===mode))
      $('addTrace').disabled=!result
      $('traceInfo').textContent=`像素范围 (${l}, ${b}) → (${r}, ${t})`+(result?` · ${result.pixels.length} 点 · 覆盖 ${(100*result.coverage).toFixed(1)}% 的列`:'')
    }
    function invalidate(){iteration++;result=null;draw()}
    buttons.forEach((btn,i)=>btn.onclick=()=>{mode=i;invalidate()})
    canvas.onclick=e=>{
      const rect=canvas.getBoundingClientRect()
      const x=Math.min(w-1,Math.floor((e.clientX-rect.left)*w/rect.width))
      const y=Math.min(h-1,Math.floor((e.clientY-rect.top)*h/rect.height))
      if(mode<2)points[mode++]=[x,y]
      else{
        ctx.drawImage(img,0,0)
        const rgb=[...ctx.getImageData(x,y,1,1).data].slice(0,3)
        form.elements.color.value='#'+rgb.map(v=>v.toString(16).padStart(2,'0')).join('')
      }
      invalidate()
    }
    form.oninput=invalidate
    form.onsubmit=async e=>{
      e.preventDefault()
      const {x0,x1,y0,y1,...params}=fields(form)
      if([x0,x1,y0,y1].some(v=>v===null))return tell('请填写四个坐标值',true)
      const [[l,b],[r,t]]=points
      const rev=++iteration
      try{
        const payload=await request('digitize',{image:file.image,name:file.data.name,bounds:[l,t,r,b],limits:[x0,y0,x1,y1],...params})
        if(rev!==iteration||!canvas.isConnected)return
        result=payload
        draw()
      }catch(e){fail(e)}
    }
    $('cancelTrace').onclick=close
    $('addTrace').onclick=()=>{close();done(result)}
    draw()
    if(demo)form.requestSubmit()
  }
  img.src='data:image/png;base64,'+file.image
}
