// Compare an existing offline preview to a manually transcribed GUI observation.
// No network, slicer execution, state changes or device file export.
import {readFile,lstat} from 'node:fs/promises';
import {resolve,join,basename,dirname} from 'node:path';
import {fileURLToPath} from 'node:url';
import {FlashPrintProbeAdapter} from '../lib/slicer.mjs';
function ensure(x){if(!x)throw Error('缺少可核验的离线预览、同一模型编号或完整的手工对照数据。')}
export function compare(id,preview,ref){
 ensure(preview?.state==='experimental_unverified' && preview.printable===false);
 ensure(ref?.source==='manual-gui' && ref.model===id && ref.material===preview.material);
 const delta={};
 for(const obj of [preview,ref]){
  ensure(Number.isSafeInteger(obj.layers) && obj.layers>0);
  for(const field of ['nozzle','bed'])ensure(Number.isFinite(obj.temperatures_c?.[field]));
  for(const field of ['min','max']){
   const v=obj.bounds_mm?.[field];
   ensure(Array.isArray(v) && v.length===3 && v.every(Number.isFinite));
  }
  ensure(obj.bounds_mm.max.every((x,i)=>x>=obj.bounds_mm.min[i]));
 }
 delta.layers=preview.layers-ref.layers;
 delta.temperatures_c=Object.fromEntries(['nozzle','bed'].map(k=>[k,preview.temperatures_c[k]-ref.temperatures_c[k]]));
 const extent=(o,i)=>o.bounds_mm.max[i]-o.bounds_mm.min[i];
 delta.span_mm=[0,1,2].map(i=>extent(preview,i)-extent(ref,i));
 ensure([...delta.span_mm,...Object.values(delta.temperatures_c)].every(Number.isFinite));
 return {state:'comparison_only',printable:false,machine_profile:'unverified',preview_minus_reference:delta};
}
export async function run(folder,reference){
 const dir=resolve(folder);
 ensure((await lstat(dir)).isDirectory());
 for(const p of [reference,join(dir,'experimental.g'),join(dir,'report.json')]){
  const info=await lstat(p);
  ensure(info.isFile() && info.size<=(p.endsWith('.g')?32*1024*1024:2*1024*1024));
 }
 const id=basename(dir);
 const preview=await new FlashPrintProbeAdapter('',dirname(dir)).report(id);
 const ref=JSON.parse((await readFile(reference,'utf8')).replace(/^\uFEFF/,''));
 return compare(id,preview,ref);
}
if(process.argv[1] && resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 try{console.log(JSON.stringify(await run(...process.argv.slice(2)),null,2))}
 catch{console.error('对照被拒绝。请检查模型目录、原始摘要、材料和参考表。');process.exitCode=2}
}
