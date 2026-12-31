// Read only an explicitly chosen text branch. Unselected nodes stay in this tab.
export function branch(row){
  const nodes=row.mapping, seen=new Set(), parts=[]
  let id=row.current_node
  if(!id)throw Error('没有当前分支')
  while(id!=null){
    if(typeof id!=='string'||seen.has(id)||!Object.hasOwn(nodes,id))throw Error('会话分支不完整或循环')
    seen.add(id)
    const n=nodes[id], m=n?.message, role=m?.author?.role
    if(!n||typeof n!=='object')throw Error('会话节点无效')
    if(['user','assistant'].includes(role)&&m.content?.content_type==='text'&&
      (!m.recipient||m.recipient==='all')&&(!m.channel||m.channel==='final')&&
      !m.metadata?.is_visually_hidden_from_conversation&&Array.isArray(m.content.parts)){
      const text=m.content.parts.filter(x=>typeof x==='string').join('\n').trim()
      if(text)parts.push((role==='user'?'提问':'回答')+'　'+text)
    }
    id=n.parent
  }
  if(!parts.length)throw Error('选定分支没有可读取的问答正文')
  return parts.reverse().join('\n\n')
}

export function citationLocation(h){
  const time=x=>{
    const ms=Math.round(x*1000)
    return [Math.floor(ms/3600000),Math.floor(ms/60000)%60,Math.floor(ms/1000)%60]
      .map(n=>String(n).padStart(2,'0')).join(':')+'.'+String(ms%1000).padStart(3,'0')
  }
  if(h.cue)return '字幕 '+h.cue+' · '+time(h.start)+' – '+time(h.end)
  return (h.page?'第 '+h.page+' 页 · ':'')+'索引段 '+h.segment
}

export function attachKnowledge({$,node,button,status,task,call,save,getBook,library,edit,totalSize}){
  const panel=$('proposal')
  function clear(){panel.replaceChildren();panel.hidden=true}
  function begin(){clear();panel.hidden=false}
  function preview(added,skipped){
    const book=getBook(),before=book.library
    if(totalSize(book)+totalSize(added)>58000000)throw Error('超出项目容量，请拆分资料')
    begin()
    const summary='新增 '+added.length+' 份，跳过 '+skipped.length+' 份。'
    panel.append(node('b',summary))
    const list=node('div','','refRows')
    for(const d of added)list.append(node('p',d.filename+' · '+d.sha256.slice(0,12)))
    for(const name of skipped)list.append(node('p','重复 · '+name))
    panel.append(list)
    if(added.length)panel.append(button('确认合入资料',()=>{
      if(getBook()!==book||before!==book.library)return status('资料已变，请重新导入。','error')
      if(totalSize(book)+totalSize(added)>58000000)return status('容量不足，请拆分项目。','error')
      book.library=[...before,...added];library();edit();status(summary+' 记得保存项目。')
    }))
    panel.append(button('取消',()=>{clear();status('未修改资料。')}))
    status(summary+' 请核对文件和来源指纹。')
  }
  async function merge(archive){
    const r=await call('knowledge/merge',{current:getBook().library,archive})
    preview(r.added,r.skipped)
  }
  async function read(id){
    clear()
    const f=$(id).files[0];$(id).value=''
    if(!f)return null
    if(f.size>16*1024*1024)throw Error('单文件上限为 16 MiB，请分批导入')
    try{return JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(await f.arrayBuffer()))}
    catch{throw Error('请选择有效的 UTF-8 JSON 文件')}
  }
  $('exportKB').onclick=task(async()=>{
    const docs=getBook().library
    if(!docs.length)throw Error('当前资料库为空')
    if(!confirm('资料包包含所有提取正文和文件名。确认仅保存在可信位置？'))return status('已取消。')
    save('knowledge-1.json',await call('knowledge/export',docs))
    status('已请求下载。资料包不含论文稿件或原始附件。')
  })
  $('importKB').onchange=task(async()=>{
    const archive=await read('importKB')
    if(!archive)return status('已取消。')
    await merge(archive)
  })
  $('chat').onchange=task(async()=>{
    const rows=await read('chat')
    if(!Array.isArray(rows)||!rows.length||rows.length>10000)throw Error('请选择包含会话数组的本地 JSON')
    begin()
    const choice=node('select',''),excerpt=node('div','','refRows')
    choice.setAttribute('aria-label','选择会话')
    choice.append(new Option('选择一条会话',''))
    rows.forEach((r,i)=>{if(r?.mapping&&r?.current_node)choice.append(new Option(String(r.title||'未命名').slice(0,160),String(i)))})
    if(choice.length===1){clear();throw Error('没有可识别的会话树')}
    let value=''
    const add=button('预览加入选中问答',task(async()=>{
      if(!value)throw Error('请先选择会话')
      const r=await fetch('/api/research/import?name=conversation-'+(Number(choice.value)+1)+'.txt',
         {method:'POST',headers:{'Content-Type':'application/octet-stream'},body:new TextEncoder().encode(value)})
      const doc=await r.json()
      if(!r.ok)throw Error(doc.detail)
      await merge(await call('knowledge/export',[doc]))
    }))
    choice.onchange=()=>{
      value='';excerpt.textContent='';add.disabled=true
      if(!choice.value)return
      try{
        value=branch(rows[Number(choice.value)]);excerpt.textContent=value;add.disabled=false
        status('仅预览选中分支的可见问答。确认前请检查敏感内容。')
      }catch(e){status(e.message,'error')}
    }
    add.disabled=true
    panel.append(choice,excerpt,add,button('取消',()=>{clear();status('未导入会话。')}))
    status('会话清单仅在本页读取。请选择一条并检查正文。')
  })
  return clear
}
