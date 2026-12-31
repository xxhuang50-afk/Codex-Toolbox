import {test} from 'node:test';
import assert from 'node:assert/strict';
import {compare} from '../tools/compare-preview.mjs';
const measured={state:'experimental_unverified',printable:false,layers:10,material:'A',
 temperatures_c:{bed:55,nozzle:205},bounds_mm:{min:[-5,-4,1],max:[5,4,3]}};
const ref={source:'manual-gui',model:'box',material:'A',layers:12,temperatures_c:{bed:55,nozzle:200},bounds_mm:{min:[0,0,0],max:[9,8,2]}};
test('translation invariant dimensions, signed differences and no promotion',()=>{
 const r=compare('box',measured,ref);
 assert.deepEqual(r.preview_minus_reference,{layers:-2,temperatures_c:{bed:0,nozzle:5},span_mm:[1,0,0]});
 assert.equal(r.printable,false);
 assert.equal(compare('box',measured,{...ref,...measured}).printable,false);
});
test('reject mismatched, malformed and altered observations',()=>{
 for(const bad of [{model:'other'},{layers:0},{material:'B'},{source:'fake'},{bounds_mm:null},{temperatures_c:{bed:NaN}}]){
  assert.throws(()=>compare('box',measured,{...ref,...bad}));
 }
 assert.throws(()=>compare('box',{...measured,printable:true},ref));
});
