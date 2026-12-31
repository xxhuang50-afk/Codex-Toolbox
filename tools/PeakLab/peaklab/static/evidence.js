// The chosen image stays in the browser. Only the evidence ZIP and current project
// are checked by the same loopback service that rendered them.
const $=id=>document.getElementById(id)
export function createVerifier({project,sha,status,save,call,node,task}){
  const panel=$('tracePanel'), entries=$('traceEntries'), files=$('traceFiles')
  let report=null
  function reset(){
    if(report&&!$('status').classList.contains('busy')) status('项目已修改，请重新核验 ZIP。')
    report=null
    panel.hidden=true
    entries.replaceChildren()
    files.replaceChildren()
    $('traceMatch').textContent=''
  }
  function line(container,first,second,third){
    let row=node('div','','traceLine')
    row.append(node('b',first),node('span',second),node('code',third))
    container.append(row)
  }
  function paint(){
    panel.hidden=false
    panel.open=true
    $('traceHeading').textContent='核验详情 · '+report.sources.length+' 份数据 · '+report.assets.length+' 个可反查文件'
    $('traceInfo').textContent=report.note
    for(const issue of report.issues)entries.append(node('div',issue,'error'))
    for(const f of report.sources)line(entries,f.key,f.name,f.sha256.slice(0,16))
    for(const a of report.assets)line(files,a.path,'图 '+a.key+'　面板 '+a.keys.join(' → '),a.sha256.slice(0,16))
    $('traceLookup').hidden=!report.assets.length
    status(report.heading,report.issues.length?'error':'')
  }
  $('verify').onchange=task(async()=>{
    const file=$('verify').files[0]
    $('verify').value=''
    if(!file)return status('已取消。')
    reset()
    if(file.size>64*1024*1024)throw Error('超过 64 MiB，请使用源码的 verify_package 校验')
    const raw=await file.arrayBuffer()
    const res=await fetch('/api/research/verify',{method:'POST',headers:{'Content-Type':'application/octet-stream'},body:raw})
    const a=await res.json()
    if(!res.ok)throw Error(a.detail||'无法核验此包')
    const book=project()
    const checked={archive_sha256:await sha(raw),verified_utc:new Date().toISOString(),
      file_count:a.count,sources:a.sources,assets:a.assets,trace:a.trace,project_status:'not_compared',issues:[]}
    const scope=a.trace?.scope==='paper'?'论文':'图件'
    const notes=[]
    if(a.trace){
      notes.push(a.trace.software+' · '+scope+'包。'+(scope==='论文'?'Word、HTML 内嵌图序与包内 PNG 相符。':'仅比较此图及关联输入。'))
    }else{
      notes.push('旧版包没有参数和版式索引，只能比对已有来源。')
    }
    if(!book){
      checked.heading=a.count+' 个文件校验通过，尚未比对项目。'
      notes.push('打开相应项目后重新选择此 ZIP，才能比对项目。')
    }else if(a.trace){
      try{
        const result=await call('compare',{trace:a.trace,book:{...book,library:[]}})
        checked.issues=result.issues
        checked.project_status=result.matches?'matched':'different'
        checked.heading=result.matches?
          a.count+' 个文件校验通过，与项目 '+a.sources.length+' 份来源一致，'+scope+'设置相符。':
          '包内文件校验通过，与当前项目有 '+result.issues.length+' 处差异。'
      }catch(e){
        checked.issues=['当前项目未能比对。'+e.message]
        checked.project_status='unverified'
        checked.heading='包内文件校验通过，项目尚未核实。'
      }
    }else{
      let same=0
      for(const s of a.sources){
        const local=book.items.find(t=>t.key===s.key)
        if(!local){checked.issues.push('项目缺少数据 '+s.key);continue}
        const actual=await sha(Uint8Array.from(atob(local.source.raw),c=>c.charCodeAt(0)))
        if(actual!==s.sha256)checked.issues.push('项目来源不一致 '+s.key)
        else same++
      }
      checked.project_status=checked.issues.length?'different':'raw_only'
      checked.heading='旧版包校验通过，'+same+' 份来源一致。参数与稿件未比对。'
    }
    checked.note=notes.join(' ')+' 摘要仅验证一致性，不能证明作者身份或科研结论。'
    report=checked
    paint()
  })
  $('traceImage').onchange=task(async()=>{
    const file=$('traceImage').files[0]
    $('traceImage').value=''
    if(!report||!file)return status('未选择图片。')
    delete report.lookup
    const output=$('traceMatch')
    output.textContent=''
    if(file.size>64*1024*1024)throw Error('单个图件不能超过 64 MiB')
    const hash=await sha(await file.arrayBuffer())
    const matches=report.assets.filter(a=>a.sha256===hash)
    report.lookup={sha256:hash,matches}
    output.textContent=matches.length?matches.map(a=>a.path+' · 图 '+a.key+' · 来源 '+a.keys.join(' → ')).join(' / '):
      '包内没有字节完全一致的文件。重编码、裁剪或重新渲染都会改变摘要。'
    output.className=matches.length?'':'error'
    status(matches.length?'图件匹配 '+matches.length+' 个文件。':'未找到完全相同的文件。',matches.length?'':'error')
  })
  $('traceSave').onclick=()=>{
    if(report)save('PeakLab-check-'+report.archive_sha256.slice(0,12)+'.json',report)
  }
  return reset
}
