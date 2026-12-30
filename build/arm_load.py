from pathlib import Path
import os,sys,json
m=Path(__file__).resolve().parent
p=m/'public'
t=Path('tools/PeakLab')
import hashlib, re, urllib.request, time, zipfile, tarfile
from packaging import tags,utils
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse
def get(u,timeout=60):
 assert urlparse(u).scheme=='https'
 for i in range(3):
  try:
   req=urllib.request.Request(u,headers={'User-Agent':'DEV21-Apple-Silicon-packaging'})
   with urllib.request.urlopen(req,timeout=timeout) as r:return r.read()
  except Exception:
   if i==2:raise
   time.sleep(2)
def download(url,target,digest):
 data=target.read_bytes() if target.exists() else get(url,110)
 assert hashlib.sha256(data).hexdigest()==digest,target.name
 if not target.exists():target.write_bytes(data)
 return target
dep=m/'mac-build'
wheels=dep/'wheels'
wheels.mkdir(exist_ok=True,parents=True)
meta=json.loads(get('https://api.github.com/repos/astral-sh/python-build-standalone/releases/tags/20261215'))
asset=next(x for x in meta['assets'] if x['name']=='cpython-3.12.16+20261215-aarch64-apple-darwin-install_only.tar.gz')
assert asset['digest'].startswith('sha256:8f49cf65aeaf5f9e412ba809c8fd298bdd06')
path=download(asset['browser_download_url'],dep/asset['name'],asset['digest'].split(':')[1])
print('CPython',asset['digest'],flush=True)
with tarfile.open(path) as tar:
 files=tar.getnames()
 print('runtime', [x for x in files if x.endswith(('/tk.tcl','/init.tcl','/python3.12','/python3')) or 'lib-dynload/_tkinter.' in x],flush=True)
platforms=list(tags.mac_platforms((26,0),'arm64'))
ordered=list(tags.cpython_tags((3,12),platforms=platforms))+list(tags.compatible_tags((3,12),interpreter='cp312',platforms=platforms))
supported={k:i for i,k in enumerate(ordered)}
data=(p/t/'desktop/requirements.txt').read_text('utf8')
packages=re.split(r'(?m)(?=^[a-zA-Z0-9_.-]+==)',data)
def test(item):
 if not item.strip() or "sys_platform == 'win32'" in item:return
 name,version=re.match(r'([a-zA-Z0-9_.-]+)==([^\s]+)',item).groups()
 u=json.loads(get('https://pypi.org/pypi/'+name+'/'+version+'/json'))
 possible=[]
 for f in u['urls']:
  fn=f['filename']
  if not fn.endswith('.whl') or f['digests']['sha256'] not in item:continue
  match=[supported[i] for i in utils.parse_wheel_filename(fn)[3] if i in supported]
  if not match:continue
  possible.append((min(match),fn,f))
 _,fn,f=min(possible)
 assert Path(fn).name==fn and urlparse(f['url']).hostname=='files.pythonhosted.org'
 result=download(f['url'],wheels/fn,f['digests']['sha256'])
 with zipfile.ZipFile(result) as z:
  assert z.testzip() is None
 return fn
with ThreadPoolExecutor(5) as ex:
 final=[n for n in ex.map(test,packages) if n]
print('wheels',len(final),'total',sum(i.stat().st_size for i in wheels.glob('*.whl')))
assert set(final)==set(i.name for i in wheels.iterdir()) and len(final)==53
