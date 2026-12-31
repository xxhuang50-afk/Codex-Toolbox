// Deliberately strict. Never guess decimal separators, headers or ambiguous field boundaries.
export const factors={'keep':1,'rad-deg':180/Math.PI,'T-mT':1000,'mT-T':0.001,'s-h':1/3600,'day-h':24}
function numeric(s,row,i){
  if(!/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/.test(s)||!Number.isFinite(+s))
    throw Error('第 '+row+' 行第 '+(i+1)+' 列缺少有效数字')
  if(!+s&&/[1-9]/.test(s.split(/[eE]/)[0]))throw Error('第 '+row+' 行数值过小')
  return +s
}
export function columns(raw,sep,header){
  if(![',','\t',';'].includes(sep))throw Error('请选择分隔符')
  if(/["\0]/.test(raw))throw Error('含引号或二进制字段，请先另存为无引号 UTF-8 数值表')
  const lines=raw.replace(/^\uFEFF/,'').split(/\r\n?|\n/)
  if(lines.at(-1)==='')lines.pop()
  if(lines.length<2+Number(header)||lines.length>100001)throw Error('需要 2 到 100000 行数据')
  const width=lines[0].split(sep).length
  if(width<2||width>64)throw Error('需要 2 到 64 列，请检查分隔符')
  const rows=lines.map((x,i)=>{
    const row=x.split(sep).map(t=>t.trim())
    if(row.length!==width)throw Error('第 '+(i+1)+' 行列数不一致，请检查空行或分隔符')
    return row
  })
  const names=header?rows.shift():rows[0].map((_,i)=>'列 '+(i+1))
  if(rows.length>100000)throw Error('最多 100000 行数据')
  return {names,rows,offset:header?2:1}
}
export function convert(table,x,y,mode){
  if(x===y||![x,y].every(i=>Number.isInteger(i)&&i>=0&&i<table.names.length))throw Error('横纵轴要选不同列')
  const factor=factors[mode]
  if(typeof factor!=='number')throw Error('换算选项无效')
  let last,up=false,down=false,dupes=0,min=Infinity,max=-Infinity
  const seen=new Set()
  const csv=table.rows.map((r,i)=>{
    const a=numeric(r[x],i+table.offset,x),b=numeric(r[y],i+table.offset,y),v=a*factor
    if(!Number.isFinite(v)||a!==0&&v===0)throw Error('第 '+(i+table.offset)+' 行换算超出数值范围')
    if(seen.has(v))dupes++
    seen.add(v);min=Math.min(min,v);max=Math.max(max,v)
    if(v>last)up=true
    if(v<last)down=true
    last=v
    return v+','+b
  })
  return {csv:csv.join('\n')+'\n',factor,min,max,dupes,direction:up&&down?'未排序':up?'升序':down?'降序':'恒定'}
}
export function mount({$,task,save,status,sha}){
  const controls=['colFile','delim','colHeader','colX','colY','colFactor']
  let candidate=null
  function invalidate(){
    candidate=null;$('colExport').disabled=$('colTrace').disabled=true
    $('colPreview').textContent='选择文件，点“读取列名”。不会改动原始文件或当前项目。'
  }
  const table=async()=>{
    const file=$('colFile').files[0]
    if(!file||file.size>8*1024*1024)throw Error('请选择不超过 8 MiB 的 UTF-8 CSV 或 TSV 文件')
    const bytes=await file.arrayBuffer()
    let raw
    try{raw=new TextDecoder('utf-8',{fatal:true}).decode(bytes)}catch{throw Error('无法读取，请先另存为 UTF-8')}
    const sep=$('delim').value==='tab'?'\t':$('delim').value
    return {file,bytes,sep,...columns(raw,sep,$('colHeader').checked)}
  }
  for(const id of controls)$(id).addEventListener('change',()=>{
    invalidate()
    if(controls.indexOf(id)<3){$('colX').replaceChildren();$('colY').replaceChildren()}
  })
  $('colRead').onclick=task(async()=>{
    invalidate()
    const {rows,names}=await table()
    for(const [i,k] of ['colX','colY'].entries()){
      $(k).replaceChildren(...names.map((v,n)=>new Option((n+1)+' · '+v,n)))
      $(k).selectedIndex=i
    }
    $('colPreview').textContent=rows.length+' 行数据。请核对首行是否为表头，并选择两列。'
    status('已读取列名，尚未换算。')
  })
  $('colCheck').onclick=task(async()=>{
    invalidate()
    const t=await table(),x=$('colX').selectedIndex,y=$('colY').selectedIndex,mode=$('colFactor').value
    const r=convert(t,x,y,mode),output=new TextEncoder().encode(r.csv)
    const record={source:t.file.name,source_sha256:await sha(t.bytes),delimiter:t.sep,header:t.offset===2,
      x_column:x+1,y_column:y+1,x_name:t.names[x],y_name:t.names[y],x_conversion:mode,x_multiplier:r.factor,
      rows:t.rows.length,repeated_x:r.dupes,order:r.direction,output_sha256:await sha(output)}
    candidate={record,output}
    $('colPreview').textContent=record.rows+' 行 · X '+r.min+' 至 '+r.max+' · '+r.direction+' · 重复 X '+r.dupes+' 行\n'+
      (r.dupes||r.direction==='未排序'?'请核对方法是否允许重复或乱序。未删除、排序或合并数据。\n':'')+
      '前 3 行（无表头）\n'+r.csv.split('\n').slice(0,3).join('\n')
    $('colExport').disabled=$('colTrace').disabled=false
    status('换算成功。请另存两列 CSV 和转换记录，再用“数据文件”导入 CSV 并核对目标单位。')
  })
  $('colExport').onclick=()=>save('columns-'+candidate.record.output_sha256.slice(0,10)+'.csv',new Blob([candidate.output],{type:'text/csv'}))
  $('colTrace').onclick=()=>save('columns-'+candidate.record.output_sha256.slice(0,10)+'.json',candidate.record)
  invalidate()
}
