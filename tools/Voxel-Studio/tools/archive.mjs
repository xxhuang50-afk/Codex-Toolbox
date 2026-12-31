// Local, non-destructive snapshots of the committed CAD revisions only.
import {DatabaseSync} from 'node:sqlite';
import {createHash} from 'node:crypto';
import {copyFile,readFile,mkdir,lstat,realpath,writeFile,constants} from 'node:fs/promises';
import {resolve,join,relative,dirname,isAbsolute,basename} from 'node:path';
import {fileURLToPath} from 'node:url';
import {FILES,openStore} from '../lib/store.mjs';
const hash=bytes=>createHash('sha256').update(bytes).digest('hex');
function ensure(ok){if(!ok)throw Error('版本、目录或校验清单异常。请勿使用残缺副本。')}
async function regular(path){
 const st=await lstat(path);ensure(st.isFile()&&await realpath(path)===path);return path;
}
// Permit only a canonical directory or Darwin's two conventional system aliases.
// Do not accept arbitrary project symlinks or compare untrusted paths lexically.
export function canonicalParent(requested,actual,platform=process.platform){
 if(requested===actual)return actual;
 ensure(platform==='darwin' && /^\/(?:var|tmp)(?:\/|$)/.test(requested)
  && ('/private'+requested).normalize('NFC')===actual.normalize('NFC'));
 return actual;
}
export async function archive(mode,from,to){
 ensure(['backup','restore'].includes(mode));
 const root=await realpath(resolve(from)),target=resolve(to),parent=dirname(target);
 const dest=join(canonicalParent(parent,await realpath(parent)),basename(target));
 const rel=relative(root,dest);
 ensure((isAbsolute(rel)||rel.split(/[\\/]/)[0]==='..'));
 const restoring=mode==='restore';
 let rows,digests={};
 if(!restoring){
  const db=new DatabaseSync(await regular(join(root,'studio.sqlite')),{readOnly:true});
  try{rows=db.prepare('SELECT id,project,parent,created,data FROM revisions ORDER BY rowid').all()}finally{db.close()}
 }else{
  const text=await readFile(await regular(join(root,'revisions.json')),'utf8');
  ensure(hash(text)===await readFile(await regular(join(root,'record.sha256')),'utf8'));
  const record=JSON.parse(text);ensure(record.version===1);
  rows=record.rows;digests=record.digests;
  ensure(Array.isArray(rows)&&digests&&typeof digests==='object'&&!Array.isArray(digests)
    &&Object.keys(digests).length===rows.length*Object.keys(FILES).length);
 }
 const ids=new Map();
 for(const r of rows){
  const d=JSON.parse(r.data);
  ensure(/^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/.test(r.id)&&!ids.has(r.id)&&
   d.id===r.id&&d.project===r.project&&d.parent===r.parent&&d.created===r.created&&
   (r.parent===null?r.project===r.id:ids.get(r.parent)===r.project));
  ids.set(r.id,r.project);
  for(const name of Object.keys(FILES)){
   const key=r.id+'/'+name,path=await regular(join(root,'models',key));
   const sum=hash(await readFile(path));
   if(restoring)ensure(digests[key]===sum);else digests[key]=sum;
  }
 }
 await mkdir(dest);
 for(const r of rows){
  await mkdir(join(dest,'models',r.id),{recursive:true});
  for(const name of Object.keys(FILES)){
   const key=r.id+'/'+name,out=join(dest,'models',key);
   await copyFile(await regular(join(root,'models',key)),out,constants.COPYFILE_EXCL);
   ensure(hash(await readFile(out))===digests[key]);
  }
 }
 if(restoring){
  (await openStore(dest)).close();
  const db=new DatabaseSync(join(dest,'studio.sqlite'));
  try{
   db.exec('PRAGMA foreign_keys=ON; BEGIN IMMEDIATE');
   const insert=db.prepare('INSERT INTO revisions(id,project,parent,created,data) VALUES(?,?,?,?,?)');
   for(const r of rows)insert.run(r.id,r.project,r.parent,r.created,r.data);
   db.exec('COMMIT');
  }finally{db.close()}
 }else{
  const text=JSON.stringify({version:1,rows,digests});
  await writeFile(join(dest,'revisions.json'),text,{flag:'wx'});
  await writeFile(join(dest,'record.sha256'),hash(text),{flag:'wx'});
 }
 return rows.length;
}
if(resolve(process.argv[1])===fileURLToPath(import.meta.url)){
 try{console.log('已核对 CAD 版本',await archive(...process.argv.slice(2)))}
 catch(e){console.error(e.message);process.exitCode=1}
}
