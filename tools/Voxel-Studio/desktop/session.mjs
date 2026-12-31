// Start a private loopback session on a free port, never the user's instrument data in tests.
import {once} from 'node:events'
import {mkdir, mkdtemp, rm} from 'node:fs/promises'
import {homedir, tmpdir} from 'node:os'
import {join} from 'node:path'
import {spawn} from 'node:child_process'
import assert from 'node:assert/strict'

const test = process.argv.includes('--self-test')
const mac = process.platform === 'darwin'
const dataRoot = test ? await mkdtemp(join(tmpdir(), 'voxel-app-')) :
  join(mac ? join(homedir(), 'Library', 'Application Support') : process.env.LOCALAPPDATA || homedir(),
    'Codex Toolbox', 'Voxel-Studio')
process.env.VOXEL_LOCAL_APP = '1'
for (const key of ['VOXEL_PRINTER_IP', 'VOXEL_CAMERA', 'VOXEL_TAILNET_HOST', 'VOXEL_TAILNET_PASSWORD', 'VOXEL_CLOUD_KEY']) delete process.env[key]
if (test) delete process.env.VOXEL_FFSLICER_PATH
const {createStudio} = await import('../server.mjs')
await mkdir(dataRoot, {recursive: true})
const server = await createStudio({dataRoot})
server.listen(0, '127.0.0.1')
await once(server, 'listening')
const base = 'http://127.0.0.1:' + server.address().port
async function stop() {
  const closed = once(server,'close')
  server.close()
  server.closeIdleConnections()
  await closed
}
if (test) {
  try {
    const health = await (await fetch(base + '/api/health')).json()
    assert(health.ready && health.localSession && !health.printerConfigured && !health.cloud)
    for(const path of ['/','/static/local.js','/static/unzip.js','/static/viewer.js']) {
      const r = await fetch(base + path)
      assert(r.ok && (await r.text()).length > 200, path)
    }
    const res = await fetch(base + '/api/generate', {method:'POST',
      headers:{'Content-Type':'application/json','X-Voxel-Studio':'1','Origin':base},
      body: JSON.stringify({prompt:health.examples.plate})})
    assert.equal(res.status, 201, await res.clone().text())
    const model = await res.json()
    const dims = Object.values(model.validation.dimensions_mm)
    assert.deepEqual(dims, [80, 50, 5])
    for (const type of ['model.stl','model.scad','model.3mf','print-package.zip']) {
      const f = await fetch(base + model.files[type])
      assert(f.ok && (await f.arrayBuffer()).byteLength > 100, type)
    }
    console.log('Voxel Studio OK | 80 x 50 x 5 | STL, SCAD, 3MF, ZIP | offline')
  } finally {
    await stop()
    await rm(dataRoot, {recursive:true,force:true})
  }
} else {
  const page = base + '/#local'
  if(mac) {
    console.log(page)
    // The launcher owns the pipe. Quit on normal close or a parent crash.
    process.stdin.on('end', () => stop().catch(()=>process.exit(1)))
    process.stdin.resume()
  } else {
    console.log('Voxel Studio · ' + page + '\nKeep this window open. Press Ctrl+C to quit.')
    if (process.platform === 'win32') {
      const open = spawn('rundll32.exe',['url.dll,FileProtocolHandler',page],{windowsHide:true,stdio:'ignore'})
      open.on('error',()=>console.error('Open the address above in your browser.'))
    }
  }
  for(const signal of ['SIGTERM','SIGINT']) process.once(signal,async()=>{await stop();process.exit(0)})
}
