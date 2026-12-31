import {createStudio} from '../server.mjs';
import {FlashPrintProbeAdapter} from '../lib/slicer.mjs';
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {join} from 'node:path';
import {tmpdir} from 'node:os';
import {once} from 'node:events';
import {mkdtemp,mkdir,writeFile,realpath} from 'node:fs/promises';
import {createHash} from 'node:crypto';
test('offline CAD keeps manual export, shows disconnect and refuses preview and transfer routes',async()=>{
 const dir=await mkdtemp(join(tmpdir(),'dev6-vx-'));
 const app=await createStudio({dataRoot:dir,slicerExecutable:'',printer:{status:async()=>{throw Error('offline')}}});
 app.listen(0,'127.0.0.1');await once(app,'listening');
 const url='http://127.0.0.1:'+app.address().port;
 const post=(s,d)=>fetch(url+s,{method:'POST',headers:{'X-Voxel-Studio':'1','Content-Type':'application/json',origin:url},body:JSON.stringify(d)});
 try{
  const stat=await (await fetch(url+'/api/printer/status')).json();
  assert.equal(stat.state,'unavailable');assert.equal(stat.protocol_verified_on_user_device,false);
  const health=await (await fetch(url+'/api/health')).json();assert.equal(health.slicer.experimental,false);
  const model=await (await post('/api/generate',{prompt:'做一个 90x58x30 的带开孔收纳盒，壁厚3毫米，孔径8毫米'})).json();
  assert(model.id);assert(!(await post('/api/models/'+model.id+'/slice',{reviewedModel:model.id})).ok);
  assert(!(await post('/api/models/'+model.id+'/send',{})).ok);
  assert(!(await fetch(url+'/files/'+model.id+'/experimental.g')).ok);
  const zip=Buffer.from(await (await fetch(url+model.files['print-package.zip'])).arrayBuffer());
  assert(zip.includes('model.stl')&&!zip.includes('experimental.g'));
  console.log('ready-for-backup',await realpath(dir));
 }finally{app.close()}
});
test('tampered offline report can never promote output to printable',async()=>{
 const d=await mkdtemp(join(tmpdir(),'vx-guard-'));await mkdir(join(d,'check'));
 const r=new FlashPrintProbeAdapter('no-engine',d), f=join(d,'check','report.json');
 await writeFile(join(d,'check','experimental.g'),'preview');
 const sha256=createHash('sha256').update('preview').digest('hex');
 for(const meta of [{sha256,printable:true},{sha256:'wrong',printable:false}]){
  await writeFile(f,JSON.stringify({state:'experimental_unverified',...meta}));
  await assert.rejects(r.report('check'),/不一致/);
 }
 assert.equal(await r.report('absent'),null);
});
