"""Cross-assemble an offline arm64 Mac app using audited, already-built platform binaries.
Run with the checked-out GitHub sources in ./public, launcher + support files in cwd.
This is a static build check. Test on a Mac before treating it as a native smoke test.
"""
import io, hashlib, re, json, tarfile, zipfile, plistlib, posixpath
from pathlib import Path, PurePosixPath
from importlib import resources
from packaging import tags, utils

import struct
def macho(b):
 if b[:4]==b'\xca\xfe\xba\xbe':
  count=struct.unpack_from('>I',b,4)[0]
  for i in range(count):
   cpu,_,off,size,_=struct.unpack_from('>5I',b,8+i*20)
   if cpu==0x100000c:return macho(b[off:off+size])
  raise ValueError("No Apple Silicon slice in universal file")
 if b[:4]!=b'\xcf\xfa\xed\xfe':return None
 cpu,sub,kind,n,_,_,_=struct.unpack_from('<7I',b,4)
 if cpu!=0x100000c:raise ValueError("Not an ARM64 slice")
 sig=False
 linked=[]
 paths=[]
 i=32
 for j in range(n):
  cmd,size=struct.unpack_from('<2I',b,i)
  if cmd==0x1d:sig=True
  if cmd in (0xc,0x80000018,0x8000001c,0x8000001f):
   start=struct.unpack_from('<I',b,i+8)[0]
   s=b[i+start:i+size].split(b'\0')[0].decode()
   (paths if cmd==0x8000001c else linked).append(s)
  i+=size
 return sig,linked,paths

base=Path(__file__).resolve().parent
src=base/'public/tools/PeakLab'
deps=base/'mac-build'
package=base/'PeakLab-2.7.2-macOS-arm64.zip'
root='PeakLab.app/Contents/'
res=root+'Resources/'
site=res+'python/lib/python3.12/site-packages/'
seen={}
native={}
srcsha={}
def sha(data):return hashlib.sha256(data).hexdigest()
def add(k,raw,execute=False):
 assert not k.startswith('/') and '..' not in PurePosixPath(k).parts and '\\' not in k,k
 folded=k.casefold()
 if folded in seen:
  if seen[folded]==sha(raw):return
  raise ValueError('duplicate '+k)
 seen[folded]=sha(raw)
 if raw[:4] in (bytes.fromhex('cffaedfe'),bytes.fromhex('cafebabe')):
  info=macho(raw)
  if info:
   assert info[0],k+' missing Mach-O code signature load command'
   native[k]=info[1:]
   execute=True
 elif k.endswith(('.so','.dylib')):raise ValueError('not a native library: '+k)
 info=zipfile.ZipInfo(k, (2026,12,30,12,0,0))
 info.create_system=3
 info.external_attr=(0o100755 if execute else 0o100644)<<16
 z.writestr(info,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=6)
def check_links():
 unresolved=[]
 for location,(linked,rpath) in native.items():
  def expand(name):
   return posixpath.normpath(name.replace('@loader_path',posixpath.dirname(location)).replace('@executable_path',res+'python/bin'))
  for link in linked:
   if link.startswith(('/usr/lib/','/System/Library/')): continue
   if link.startswith('@rpath/'):
    possible=[expand(link.replace('@rpath',prefix)) for prefix in rpath+['@executable_path/../lib']]
   else:possible=[expand(link)]
   if not any(k in native or k.startswith(('/usr/lib/','/System/Library/')) for k in possible):
    unresolved.append((location,link,possible[:2]))
 if unresolved:
  print('Unresolved',len(unresolved),unresolved[:5])
  raise ValueError('unresolved native dependencies')
with zipfile.ZipFile(package,'w') as z:
 add(root+'Info.plist',plistlib.dumps({
    'CFBundleExecutable':'PeakLab','CFBundleIdentifier':'io.github.xxhuang50-afk.peaklab',
    'CFBundleName':'PeakLab','CFBundleDisplayName':'PeakLab · Codex Toolbox',
    'CFBundleIconFile':'PeakLab.icns','CFBundleVersion':'2.7.2','CFBundleShortVersionString':'2.7.2',
    'CFBundlePackageType':'APPL','CFBundleDevelopmentRegion':'zh_CN','CFBundleInfoDictionaryVersion':'6.0',
    'LSMinimumSystemVersion':'14.0','LSArchitecturePriority':['arm64'],'NSHighResolutionCapable':True,
    'LSApplicationCategoryType':'public.app-category.education'}))
 add(root+'PkgInfo',b'APPL????')
 add(root+'MacOS/PeakLab',(base/'PeakLab').read_bytes(),True)
 add(res+'PeakLab.icns',(src/'desktop/PeakLab.icns').read_bytes())
 add(res+'launch.py',(base/'launch.py').read_bytes())
 add(res+'tools/SharedUI/toolbox_ui.py',(src.parent/'SharedUI/toolbox_ui.py').read_bytes())
 add(res+'tools/PeakLab/LICENSE',(src/'LICENSE').read_bytes())
 add(res+'LICENSE',(src.parents[1]/'LICENSE').read_bytes())
 for path in sorted((src/'peaklab').rglob('*')):
  key=path.relative_to(src).as_posix()
  if path.is_file() and '__pycache__' not in key and not path.name.endswith('.pyc'):
   assert not path.is_symlink()
   add(res+'tools/PeakLab/'+key,path.read_bytes())
 runtime=next(deps.glob('cpython-*.tar.gz'))
 assert sha(runtime.read_bytes())=='8f49cf65aeaf5f9e412ba809c8fd298bdd062e51995dcbe68fc566d70495ead4'
 srcsha[runtime.name]=sha(runtime.read_bytes())
 with tarfile.open(runtime) as tf:
  for r in tf:
   k=r.name
   if not r.isfile() or not (k=='python/bin/python3.12' or k.startswith('python/lib/')):continue
   if '/site-packages/' in k or '/ensurepip/_bundled/' in k or '/pkgconfig/' in k:continue
   if k.endswith(('.pyc','.tbd.in','.a')) or '/__pycache__/' in k:continue
   add(res+k,tf.extractfile(r).read(),bool(r.mode&0o111))
 lock=(src/'desktop/requirements.txt').read_text('utf8')
 platforms=list(tags.mac_platforms((14,0),'arm64'))
 allowed=set(tags.cpython_tags((3,12),platforms=platforms))|set(tags.compatible_tags((3,12),interpreter='cp312',platforms=platforms))
 assert len(list((deps/'wheels').glob('*.whl')))==53
 for w in sorted((deps/'wheels').glob('*.whl')):
  a=sha(w.read_bytes())
  assert a in lock and utils.parse_wheel_filename(w.name)[3]&allowed,w.name
  if w.name.split('-')[0] in {'pyinstaller','pyinstaller_hooks_contrib','macholib','altgraph'}:continue
  srcsha[w.name]=a
  with zipfile.ZipFile(w) as wh:
   for item in wh.infolist():
    k=item.filename
    if item.is_dir() or k.endswith('.pyc'):continue
    if k.split('/')[0].endswith('.data'):
     prefix,kind,tail=k.split('/',2)
     if kind=='scripts':continue
     if kind=='data':dest=res+'python/'+tail
     elif kind in {'platlib','purelib'}:dest=site+tail
     else:raise ValueError(kind)
    else:dest=site+k
    add(dest,wh.read(item))
 add(res+'Component-SHA256.json',json.dumps(srcsha,indent=2).encode())
 add('Start.html',(src/'peaklab/static/plot-guide.html').read_bytes())
 check_links()
with zipfile.ZipFile(package) as test:
 assert test.testzip() is None
 assert len(test.namelist())==len(seen)
 assert (test.getinfo(root+'MacOS/PeakLab').external_attr>>16)&0o111
 assert (test.getinfo(res+'python/bin/python3.12').external_attr>>16)&0o111
 for path in ['launch.py','python/lib/tcl9.0/init.tcl','python/lib/tk9.0/tk.tcl','python/lib/python3.12/os.py','tools/PeakLab/peaklab/static/bench-ui.js','tools/PeakLab/peaklab/desktop.py','tools/SharedUI/toolbox_ui.py']:
  assert len(test.read(res+path))>100
 for path in test.namelist():
  if path.startswith(res+'tools/') and path.endswith('.py'):compile(test.read(path),path,'exec')
 print('verified',len(native),'ARM64 Mach-O binaries,',len(seen),'regular files')
 print('compressed bytes',package.stat().st_size,'sha256',sha(package.read_bytes()))
