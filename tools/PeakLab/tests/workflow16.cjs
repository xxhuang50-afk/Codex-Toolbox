const {chromium}=require('playwright')
const fs=require('node:fs'), path=require('node:path'), assert=require('node:assert/strict')
const file=n=>path.join(process.argv[2],n)
;(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:process.env.CHROME})
 const page=await browser.newPage({viewport:{width:1480,height:990}})
 const errors=[]
 page.on('pageerror',e=>errors.push(e.message))
 page.on('dialog',d=>d.accept())
 page.setDefaultTimeout(24000)
 const check=async()=>{
   await page.locator('#status:not(.busy)').waitFor()
   assert(!await page.locator('#status.error').count(),await page.innerText('#status'))
 }
 const click=async selector=>{await page.click(selector);await check()}
 const upload=async(s,n)=>{await page.setInputFiles(s,file(n));await check()}
 const save=async(s,n)=>{
   const [d]=await Promise.all([page.waitForEvent('download'),page.click(s)])
   await d.saveAs(file(n));await check()
 }
 try{
   await page.goto('http://127.0.0.1:'+process.env.PEAK_TEST_PORT+'/static/research.html')
   await page.selectOption('#kind','XRD')
   await page.setInputFiles('#file',file('synthetic-xrd.csv'))
   await page.fill('#sample','SYN-16')
   await page.fill('#experiment','合成双峰 · 固定步长 0.002° · 仅供软件复核')
   await page.fill('#yunit','counts')
   await page.fill('#prominence','5')
   await page.fill('#wave','1.5406')
   await click('#run')
   await save('#record','analysis.json')
   const rec=JSON.parse(fs.readFileSync(file('analysis.json')))
   const [a,b]=rec.results.peaks, d=rec.results.residual
   assert.equal(rec.results.peaks.length,2)
   assert.match(await page.innerText('#stats'),/RMSE/)
   await page.click('button[data-tab="fig"]')
   await page.fill('#keys','s1')
   await page.fill('#caption','合成 XRD 双峰的联合拟合与残差。空心点标示信号，虚线表示拟合，点线为残差零线。')
   const alt='上图横轴为 2θ，单位为度，纵轴为计数。左峰在 '+a.center.toFixed(3)+'°，比右侧 '+b.center.toFixed(3)+'° 的峰更高、更窄。下图残差围绕零线波动，窗口外留空。'
   await page.fill('#altText',alt)
   await page.check('#residuals');await page.check('#editSvg')
   await page.selectOption('#size','160')
   await page.selectOption('#palette','Graphite')
   await page.fill('#plateHeight','84')
   await page.selectOption('#dpi','600')
   await click('#compose')
   assert.equal(await page.locator('#plate').getAttribute('alt'),alt)
   await save('#points','residuals.csv')
   await save('#downloads button:nth-of-type(4)','figure.zip')
   await page.click('button[data-tab="paper"]')
   await page.fill('#title','合成 XRD 双峰的拟合与残差复核')
   await page.fill('#author','PeakLab 2.7  ·  软件验证示例')
   await page.fill('#abstract','用峰位与半高全宽已知的合成谱检查分析、绘图及论文导出。数据不来自实验。')
   await page.fill('#chapters [aria-label="章标题"]','峰形与误差')
   await page.fill('#chapters textarea',
     '对两个峰同时拟合伪 Voigt 线型和线性背景。见 [fig:f1] 和 [tab:s1]。两峰中心分别为 '+a.center.toFixed(5)+'° 和 '+b.center.toFixed(5)+'°，半高全宽为 '+a.fwhm.toFixed(5)+'° 和 '+b.fwhm.toFixed(5)+'°。\n'+
     '在 '+d.total+' 个采样点中，有 '+d.n+' 个位于拟合窗口内。按信号减拟合值计算，残差均方根为 '+d.rmse.toFixed(5)+' counts。未参与拟合的点不计入误差。'.trim())
   await click('#check')
   assert.match(await page.innerText('#reading'),/见 图 1 和 表 1/)
   await save('[data-fmt=zip]','publication.zip')
   await save('#save','project.json')
   await page.reload()
   await upload('#open','project.json')
   await upload('#verify','figure.zip')
   await upload('#verify','publication.zip')
   await page.click('button[data-tab="fig"]')
   await page.locator('#plates').getByText('查看与调整').click()
   await check()
   assert.equal(await page.inputValue('#altText'),alt)
   assert(await page.isChecked('#residuals'))
   assert(await page.isChecked('#editSvg'))
   await page.setViewportSize({width:390,height:840})
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1))
   assert.deepEqual(errors,[])
   console.log('Browser XRD CSV, analysis, figure/CSV, publication, references, ZIP verification, reload and 390px OK')
 }catch(e){console.log(await page.locator('#status').allTextContents());throw e}
 finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
