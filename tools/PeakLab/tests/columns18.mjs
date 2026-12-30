import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
const {columns,convert}=await import('data:text/javascript;base64,'+readFileSync(new URL('../peaklab/static/columns.js',import.meta.url)).toString('base64'))
const sample=columns('\ufefftime,volts,signal\r\n3600,3,1e2\r\n86400,2,-3.5\r\n',',',true)
assert.equal(convert(sample,0,2,'s-h').csv,'1,100\n24,-3.5\n')
for(const [mode,n,value] of [['rad-deg',Math.PI,180],['day-h',2,48],['T-mT',1.2,1200],['mT-T',250,.25]]){
  assert.equal(convert(columns('0;0\n'+n+';1',';',false),0,1,mode).max,value)
}
const mixed=convert(columns('1\t2\n0\t1\n1\t4','\t',false),0,1,'keep')
assert.equal(mixed.dupes,1);assert.equal(mixed.direction,'未排序')
assert.equal(mixed.csv,'1,2\n0,1\n1,4\n')
for(const x of ['','oops','0xff','NaN','-Infinity','1e-400','"foo"', '1e306','3,4','2\n']){
  assert.throws(()=>convert(columns('A,B\n1,2\n'+x+',3\n',',',true),0,1,'T-mT'))
}
assert.throws(()=>convert(sample,1,1,'keep'))
assert.throws(()=>convert(sample,1,2,'other'))
console.log('CSV18 OK: five conversions, UTF8, column order, repeated X and 12 invalid inputs')
