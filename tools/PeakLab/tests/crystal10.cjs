const {chromium}=require('playwright')
const fs=require('node:fs'),assert=require('node:assert/strict'),path=require('node:path')
const salt=(a,name)=>({name,mimeType:'chemical/x-cif',buffer:Buffer.from([
 'data_salt','_cell_length_a '+a,'_cell_length_b '+a,'_cell_length_c '+a,
 '_cell_angle_alpha 90','_cell_angle_beta 90','_cell_angle_gamma 90',"_space_group_name_H-M_alt 'F m -3 m'",
 'loop_','_atom_site_label','_atom_site_type_symbol','_atom_site_fract_x','_atom_site_fract_y','_atom_site_fract_z',
 'Na1 Na 0 0 0','Cl1 Cl 0.5 0.5 0.5',''].join('\n'))})
;(async()=>{
 const b=await chromium.launch({headless:true,executablePath:process.env.CHROME})
 const dir=process.argv[2],p=await b.newPage({viewport:{width:1440,height:930},acceptDownloads:true})
 const errors=[]
 p.on('pageerror',e=>errors.push(e.message))
 p.on('dialog',d=>d.accept())
 p.setDefaultTimeout(16000)
 const done=async()=>{
   await p.locator('#status:not(.busy)').waitFor()
   assert.equal(await p.locator('#status.error').count(),0,await p.innerText('#status'))
 }
 const run=async()=>{
   await p.click('#run');await done()
   return JSON.parse(await p.textContent('#result'))
 }
 const download=async(selector,n)=>{
   const [d]=await Promise.all([p.waitForEvent('download',{timeout:45000}),p.click(selector)])
   await d.saveAs(path.join(dir,n));await done()
 }
 try{
   await p.goto('http://127.0.0.1:'+process.env.PEAK_TEST_PORT+'/static/research.html')
   await p.click('#template');await run()
   await p.selectOption('#kind','Crystal')
   await p.fill('#sample','DEV10 acceptance');await p.fill('#experiment','Two synthetic ordered ionic lattices')
   for(const [k,a] of [['film',4],['substrate',6]]){
     await p.selectOption('#'+k+'Mode','cif')
     await p.setInputFiles('#'+k+'File',salt(a,k+'.cif'))
   }
   await p.click('#elastic summary')
   await p.fill('#stiff','140 60 60 0 0 0\n60 140 60 0 0 0\n60 60 140 0 0 0\n0 0 0 40 0 0\n0 0 0 0 40 0\n0 0 0 0 0 40')
   let r=await run()
   assert.equal(r.sources.film.atoms,8)
   assert(Math.abs(r.results.plane_stress.Ex_GPa-104)<1e-8)
   assert(Math.abs(r.results.fx_pct+100/3)<1e-8)
   await p.locator('#crystalResult button').first().click()
   assert.equal(await p.inputValue('#filmRepeat'),'3')
   assert.equal(await p.inputValue('#substrateRepeat'),'2')
   r=await run()
   assert.equal(r.results.fx_pct,0)
   await p.screenshot({path:path.join(dir,'crystal10.png'),fullPage:true})
   await p.selectOption('#filmMode','xrd')
   await p.selectOption('#filmXrd','s1')
   await p.fill('#filmRepeat','1');await p.fill('#substrateRepeat','1')
   await p.fill('#stiff','')
   r=await run()
   assert.equal(r.sources.film.kind,'XRD')
   assert.equal(r.results.film.symmetry,null)
   assert.equal(r.sources.substrate.atoms,8)
   await download('#structureSave','recipe.json')
   await p.click('button[data-tab="fig"]')
   await p.fill('#keys','s2 s4');await p.fill('#caption','Cell and indexed diffraction comparison');await p.selectOption('#dpi','300')
   await p.click('#compose');await done()
   await p.click('button[data-tab="paper"]')
   await p.fill('#chapters textarea','[fig:f1] [tab:s2] [tab:s4]')
   await download('[data-fmt=zip]','crystal10.zip')
   await download('#save','crystal10.json')
   await p.reload()
   await p.setInputFiles('#open',path.join(dir,'crystal10.json'));await done()
   await p.setInputFiles('#verify',path.join(dir,'crystal10.zip'));await done()
   assert.match(await p.textContent('#status'),/4 份来源一致/)
   await p.locator('#items .line').nth(3).getByText('复制参数').click()
   assert.equal(await p.inputValue('#filmXrd'),'@saved')
   let again=await run()
   assert.equal(again.sources.film.sha256,r.sources.film.sha256)
   assert.equal(again.sources.substrate.sha256,r.sources.substrate.sha256)
   await p.setViewportSize({width:390,height:844})
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1))
   await p.fill('#filmU','0 0 1');await p.click('#run')
   await p.locator('#status.error').waitFor()
   assert.equal(await p.textContent('#count'),'5')
   await p.click('#reset');await p.fill('#sample','legacy');await p.fill('#experiment','DEV09 JSON')
   await p.selectOption('#crystalMode','json')
   await p.fill('#paste',JSON.stringify({film:{cell:[4,4,4,90,90,90]},substrate:{cell:[4,4,4,90,90,90]}}))
   assert.equal((await run()).results.fx_pct,0)
   await p.selectOption('#crystalMode','form')
   await p.fill('#filmCell','3 3 3 90 90 90');await p.fill('#substrateCell','4 4 4 90 90 90')
   assert.equal((await run()).results.fx_pct,-25)
   await p.selectOption('#crystalMode','json')
   assert.equal((await run()).results.fx_pct,0)
   assert.deepEqual(errors,[])
   console.log('CIF pair, stress, period apply, XRD, external hashes, SVG/DOCX, restore, replay, validation, 390px and DEV09 JSON OK')
 }catch(e){
   console.log(errors,await p.locator('#status').allTextContents())
   await p.screenshot({path:path.join(dir,'cl-error.png')});throw e
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
