// The source payload stays in the local project. All scientific computations run in Python.
const $=id=>document.getElementById(id), val=id=>$(id).value.trim()
const sides=['film','substrate']
const names={film:'薄膜',substrate:'衬底'}
function text(tag,t){
  const n=document.createElement(tag)
  n.textContent=t
  return n
}
function vector(raw,n,integer=false){
  let a=raw.trim().split(/[\s,，]+/).map(v=>v===''?NaN:Number(v))
  if(a.length!==n||a.some(v=>!(integer?Number.isSafeInteger(v):Number.isFinite(v))))
    throw Error('每行需要 '+n+' 个'+(integer?'整数':'有限数字'))
  return a
}
function int(id,low,high){
  let [v]=vector(val(id),1,true)
  if(v<low||v>high)throw Error('数值范围为 '+low+' 到 '+high)
  return v
}
function rows(raw,n){
  return raw?raw.split(/\r?\n/).filter(x=>x.trim()).map(x=>vector(x,n)):[]
}
function sideUI(k){
  return '<fieldset><legend>'+names[k]+'</legend><label>结构来源<select id="'+k+'Mode">'+
    '<option value="cell">晶胞参数</option><option value="cif">晶体文件 · CIF</option>'+
    '<option value="xrd">项目 XRD · 仅立方晶系</option></select></label>'+
    '<div id="'+k+'CellBox"><label>a b c（Å）及 α β γ（°）<input id="'+k+'Cell" placeholder="如 4 4 4 90 90 90"></label>'+
    '<details><summary>分数坐标与物种（可选）</summary><label>每行填写物种正整数和 x y z<textarea rows="3" id="'+k+'Atoms" placeholder="如 14 0 0 0"></textarea></label></details></div>'+
    '<div id="'+k+'CifBox"><label>有序晶体 · 单个数据块<input id="'+k+'File" type="file" accept=".cif"></label><small id="'+k+'Info"></small></div>'+
    '<div id="'+k+'XrdBox"><label>已指定反射的 XRD<select id="'+k+'Xrd"></select></label><small>按匹配峰重算立方 a，不推测原子或空间群。</small></div>'+
    '<div class="pair"><label>晶面 (h k l)<input id="'+k+'Plane"></label><label>面内周期<input id="'+k+'Repeat" type="number" min="1" max="1000"></label>'+
    '<label>方向 u [uvw]<input id="'+k+'U"></label><label>方向 v [uvw]<input id="'+k+'V"></label></div></fieldset>'
}
export function createCrystal({items,sha,status,copy,save,task}){
  const state={}
  $('crystalForm').innerHTML=sides.map(sideUI).join('')+
    '<div class="pair"><label>周期搜索上限<input type="number" min="0" max="50" id="limit"></label>'+
    '<label>对称容差（Å）<input type="number" step="any" min="1e-8" max=".1" id="tolerance"></label></div>'+
    '<small>0 关闭搜索。比较固定取向的整数对，按两个方向中较大的绝对失配排序。</small>'+
    '<details id="elastic"><summary>薄膜弹性刚度（可选）</summary><label>原笛卡尔系 6 × 6，GPa，工程剪切<textarea id="stiff" rows="6" spellcheck="false" placeholder="按 11 22 33 23 13 12 排列"></textarea></label></details>'+
    '<button id="structureSave">下载结构输入 JSON</button>'
  function visible(){
    const crystal=val('kind')==='Crystal'
    const form=crystal&&val('crystalMode')==='form'
    $('crystalSwitch').hidden=!crystal;$('crystalForm').hidden=!form
    $('file').parentElement.hidden=form;$('fileInfo').hidden=form;$('pasteLabel').hidden=form
    if(crystal)$('tip').textContent=form?'u 与 v 需位于晶面内并与法向组成右手系。CIF 仅支持有序全占位。':'读取 DEV09 晶胞 JSON 或已下载的结构输入。'
  }
  function side(k){
    for(const f of ['Cell','Cif','Xrd'])$(k+f+'Box').hidden=val(k+'Mode')!==f.toLowerCase()
  }
  function refresh(){
    for(const k of sides){
      const menu=$(k+'Xrd'), old=menu.value
      menu.replaceChildren(new Option('请选择带 hkl 的数据',''))
      if(state[k]?.xrd)menu.add(new Option('项目内封存 · '+state[k].xrd.sample,'@saved'))
      for(const item of items()){
        if(item.source.kind==='XRD'&&item.source.indices?.length)
          menu.add(new Option(item.key+' · '+item.source.sample,item.key))
      }
      menu.value=Array.from(menu.options).some(x=>x.value===old)?old:''
    }
  }
  function load(data={}){
    $('crystalMode').value='form'
    for(const k of sides){
      const x=data[k]||{}
      state[k]={cif:x.cif,xrd:x.xrd}
      $(k+'Mode').value=x.cif?'cif':x.xrd?'xrd':'cell'
      $(k+'File').value=''
      $(k+'Info').textContent=x.cif?'项目内封存 · '+x.cif.name:''
      $(k+'Cell').value=(x.cell||[]).join(' ')
      $(k+'Atoms').value=(x.positions||[]).map((p,i)=>[x.species[i],...p].join(' ')).join('\n')
      $(k+'Plane').value=(x.plane||[0,0,1]).join(' ')
      $(k+'U').value=(x.u||[1,0,0]).join(' ')
      $(k+'V').value=(x.v||[0,1,0]).join(' ')
      $(k+'Repeat').value=x.repeat??1
      side(k)
    }
    $('stiff').value=(data.stiffness_GPa||[]).map(x=>x.join(' ')).join('\n')
    $('elastic').open=!!$('stiff').value
    $('tolerance').value=data.symprec_A??.00001
    $('limit').value=data.search_limit??(data.film?0:12)
    refresh()
    for(const k of sides)$(k+'Xrd').value=state[k].xrd?'@saved':''
    visible()
  }
  async function collect(){
    const result={search_limit:int('limit',0,50),symprec_A:vector(val('tolerance'),1)[0]}
    for(const k of sides){
      let value={plane:vector(val(k+'Plane'),3,true),u:vector(val(k+'U'),3,true),
        v:vector(val(k+'V'),3,true),repeat:int(k+'Repeat',1,1000)}
      const mode=val(k+'Mode')
      if(mode==='cell'){
        if(!val(k+'Cell'))throw Error('请填写'+names[k]+'晶胞或选择其他来源')
        value.cell=vector(val(k+'Cell'),6)
        const a=rows(val(k+'Atoms'),4)
        if(a.some(p=>!Number.isSafeInteger(p[0])||p[0]<1))throw Error('物种应为正整数')
        value.species=a.map(p=>p[0]);value.positions=a.map(p=>p.slice(1))
      }else if(mode==='xrd'){
        const id=val(k+'Xrd')
        value.xrd=id==='@saved'?state[k].xrd:items().find(i=>i.key===id)?.source
        if(!value.xrd)throw Error('先在 XRD 中填写波长、反射位置及 hkl，计算后再选取')
      }else{
        const f=$(k+'File').files[0]
        if(f){
          if(f.size>2*1024*1024)throw Error('每份 CIF 不超过 2 MiB')
          const bytes=new Uint8Array(await f.arrayBuffer())
          let raw=''
          for(let i=0;i<bytes.length;i+=16384)raw+=String.fromCharCode(...bytes.subarray(i,i+16384))
          value.cif={name:f.name,raw:btoa(raw),sha256:await sha(bytes)}
        }else value.cif=state[k].cif
        if(!value.cif)throw Error('请选择'+names[k]+' CIF 文件')
      }
      result[k]=value
    }
    if(val('stiff')){
      result.stiffness_GPa=rows(val('stiff'),6)
      if(result.stiffness_GPa.length!==6)throw Error('薄膜刚度必须有六行')
    }
    return result
  }
  function result(record,item,add){
    const box=$('crystalResult')
    box.replaceChildren()
    if(record.datatype!=='Crystal')return
    const r=record.results
    for(const k of sides){
      add(names[k]+' d / Å',r[k].d_A)
      const meta=record.sources?.[k]
      if(meta)box.append(text('p',names[k]+' · '+meta.name+' · '+(meta.kind==='XRD'?'XRD 立方 a = '+meta.a_A.toPrecision(7)+' Å':
        meta.declared+'，'+meta.sites+' 个位点展开为 '+meta.atoms+' 个原子')+' · '+meta.sha256.slice(0,12)))
    }
    if(r.plane_stress){
      const v=r.plane_stress
      add('面内 Eₓ / GPa',v.Ex_GPa);add('面内 Eᵧ / GPa',v.Ey_GPa)
      add('Gxy / GPa',v.Gxy_GPa);add('νxy',v.nu_xy)
      box.append(text('h3','平面应力 Q · GPa'),text('small','按 11、22、12 排列，工程剪切'))
      const table=document.createElement('table')
      for(const row of v.Q_GPa){
        const tr=table.insertRow()
        for(const n of row)tr.insertCell().textContent=String(+n.toPrecision(6))
      }
      box.append(table)
    }
    if(r.periods?.length){
      box.append(text('h3','周期候选 · 薄膜 m / 衬底 n'),text('small','使用候选只填写输入。再次计算会新增记录，原结果不变。'))
      const table=document.createElement('table'),head=table.insertRow()
      for(const t of ['m ∶ n','x (%)','y (%)',''])head.append(text('th',t))
      for(const p of r.periods){
        const tr=table.insertRow()
        tr.insertCell().textContent=p.m+' ∶ '+p.n
        for(const v of [p.fx_pct,p.fy_pct])tr.insertCell().textContent=v.toFixed(5)
        const b=text('button','使用')
        b.onclick=()=>{
          copy(item)
          $('filmRepeat').value=p.m;$('substrateRepeat').value=p.n
          status('已由 '+item.key+' 填入 '+p.m+' ∶ '+p.n+' 周期。请核对样品编号并重新计算。')
          $('filmRepeat').scrollIntoView({block:'center'})
        }
        tr.insertCell().append(b)
      }
      box.append(table)
    }
  }
  for(const k of sides){
    $(k+'Mode').onchange=()=>side(k)
    $(k+'File').onchange=()=>{
      state[k].cif=null
      $(k+'Info').textContent=$(k+'File').files[0]?.name||''
    }
  }
  $('crystalMode').onchange=visible
  $('structureSave').onclick=task(async()=>{
    const obj=await collect()
    save('crystal-input.json',obj)
    status('结构输入含嵌入的原始文件，下载后请妥善保存。计算时再验证物理约束。')
  })
  load()
  return {visible,load,refresh,result,collect,editing:()=>val('kind')==='Crystal'&&val('crystalMode')==='form'}
}
