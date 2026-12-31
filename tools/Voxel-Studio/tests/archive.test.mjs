import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mkdtemp,realpath,mkdir,writeFile,readdir,readFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {canonicalParent,archive} from '../tools/archive.mjs';
import {createStudio} from '../server.mjs';
import {openStore} from '../lib/store.mjs';
import {once} from 'node:events';
test('CAD-only snapshot, source separation, no overwrite, restored ID, tamper rejection',async()=>{
 const root=await realpath(await mkdtemp(join(tmpdir(),'vx6-')));
 const [src,snap,dest]=['原始 data','快照','已恢复'].map(n=>join(root,n));
 const app=await createStudio({dataRoot:src,slicerExecutable:''});
 app.listen(0,'127.0.0.1');await once(app,'listening');let model;
 try{
  let url='http://127.0.0.1:'+app.address().port;
  model=await (await fetch(url+'/api/generate',{method:'POST',headers:{origin:url,'X-Voxel-Studio':'1','Content-Type':'application/json'},body:JSON.stringify({prompt:'90x58x30 的收纳盒，壁厚3毫米'})})).json();assert(model.id);
 }finally{app.close();await once(app,'close')}
 await mkdir(join(src,'slices'));await writeFile(join(src,'.env'),'excluded');
 assert.equal(await archive('backup',src,snap),1);
 assert.deepEqual((await readdir(snap)).sort(),['models','record.sha256','revisions.json']);
 await assert.rejects(archive('backup',src,snap));
 assert.equal(await archive('restore',snap,dest),1);
 const store=await openStore(dest);
 try{assert.equal(store.list()[0].id,model.id);assert.deepEqual(await store.file(model.id,'model.stl'),await readFile(join(src,'models',model.id,'model.stl')))}
 finally{store.close()}
 await writeFile(join(snap,'models',model.id,'model.stl'),'test');
 await assert.rejects(archive('restore',snap,join(root,'bad')));
 await assert.rejects(archive('backup',src,join(src,'nested')));
});
test('allowed Darwin aliases stay canonical; unrelated links remain rejected',()=>{
 assert.equal(canonicalParent('/var/folders/abc','/private/var/folders/abc','darwin'),'/private/var/folders/abc');
 assert.equal(canonicalParent('/tmp/原件','/private/tmp/原件','darwin'),'/private/tmp/原件');
 assert.throws(()=>canonicalParent('/tmp/child','/private/tmp/other','darwin'));
 assert.throws(()=>canonicalParent('/var/folders/x','/private/var/folders/x','linux'));
 assert.throws(()=>canonicalParent('/various','/private/various','darwin'));
});
